from fastapi import FastAPI, File, UploadFile, Form, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
import os
import re
import uuid
import json
import base64
import logging
import time
from langchain_mistralai import ChatMistralAI
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image as RLImage
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit
from datetime import datetime
import io
from xml.sax.saxutils import escape as xml_escape

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

FREE_VISION_MODELS = [
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "openrouter/free",
]

current_model_index = 0
model_failures = {}

def get_available_model():
    global current_model_index
    if not OPENROUTER_API_KEY:
        return None, "OPENROUTER_API_KEY not set"
    for i in range(len(FREE_VISION_MODELS)):
        idx = (current_model_index + i) % len(FREE_VISION_MODELS)
        model = FREE_VISION_MODELS[idx]
        last_fail = model_failures.get(model, 0)
        if time.time() - last_fail > 300:
            return model, None
    return FREE_VISION_MODELS[current_model_index % len(FREE_VISION_MODELS)], None

def mark_model_failed(model):
    global current_model_index
    model_failures[model] = time.time()
    idx = FREE_VISION_MODELS.index(model) if model in FREE_VISION_MODELS else 0
    current_model_index = (idx + 1) % len(FREE_VISION_MODELS)
    logger.warning(f"Model {model} failed, next: {FREE_VISION_MODELS[current_model_index]}")

def mark_model_success(model):
    global current_model_index
    model_failures.pop(model, None)
    current_model_index = FREE_VISION_MODELS.index(model) if model in FREE_VISION_MODELS else 0

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "You are on a home page of this API"}

@app.get("/models")
def list_models():
    return {
        "api_key_set": bool(OPENROUTER_API_KEY),
        "current_model_index": current_model_index,
        "active_model": FREE_VISION_MODELS[current_model_index % len(FREE_VISION_MODELS)],
        "failed_models": list(model_failures.keys()),
        "all_models": FREE_VISION_MODELS,
    }

@app.post("/predict/")
async def predict(
    xray: UploadFile = File(...),
    symptoms: str = Form(...),
    additionalNotes: str = Form(default="")
):
    filepath = None
    try:
        if not OPENROUTER_API_KEY:
            raise HTTPException(status_code=500, detail="Server configuration error: API key not configured.")

        if not xray.filename:
            raise HTTPException(status_code=400, detail="No file uploaded.")

        ext = os.path.splitext(xray.filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Invalid file type '{ext}'. Allowed: JPG, PNG, WebP, BMP.")

        content_type = xray.content_type or ""
        if content_type and content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(status_code=400, detail=f"Invalid file MIME type '{content_type}'.")

        image_contents = await xray.read()

        if not image_contents or len(image_contents) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        if len(image_contents) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB.")

        os.makedirs("predict", exist_ok=True)

        filename = f"{uuid.uuid4()}{ext or '.png'}"
        filepath = f"predict/{filename}"

        try:
            with open(filepath, "wb") as f:
                f.write(image_contents)
        except OSError as e:
            logger.error(f"Failed to save image: {e}")
            raise HTTPException(status_code=500, detail="Failed to save uploaded image to disk.")

        image_base64 = base64.b64encode(image_contents).decode('utf-8')

        symptoms_list = []
        try:
            symptoms_data = json.loads(symptoms)
            symptoms_list = [key for key, value in symptoms_data.items() if value]
        except (json.JSONDecodeError, TypeError):
            symptoms_list = [s.strip() for s in symptoms.split(',') if s.strip()]

        prompt = f"""You are an expert radiologist AI assistant specializing in pneumonia detection from chest X-ray images, don't say extra things just analys xray and tell to user about xray repot like a radiologist not chatbot.

PATIENT SYMPTOMS:
- Reported symptoms: {', '.join(symptoms_list) if symptoms_list else 'None reported'}

ADDITIONAL MEDICAL NOTES:
{additionalNotes if additionalNotes else 'No additional notes provided'}

ANALYSIS REQUIRED:
Please analyze the provided chest X-ray image and provide:
1. Pneumonia Likelihood (High/Medium/Low)
2. Key indicators visible in the X-ray
3. Correlation with reported symptoms
4. Confidence Level (provide as a percentage number, e.g., "Confidence: 85%")
5. Recommended next steps
6. Other relevant observations

IMPORTANT: Always include the confidence level as "Confidence: XX%" in your response where XX is a number between 0-100.

Please provide a structured, professional assessment suitable for medical professionals."""

        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_base64}"
                    },
                },
            ]
        )

        prediction_text = None
        last_error = None

        for attempt in range(len(FREE_VISION_MODELS)):
            model_name, skip_reason = get_available_model()
            if not model_name:
                raise HTTPException(status_code=500, detail=f"No API key configured: {skip_reason}")

            logger.info(f"Attempting model: {model_name} (attempt {attempt + 1})")
            try:
                llm = ChatOpenAI(
                    model=model_name,
                    openai_api_base="https://openrouter.ai/api/v1",
                    api_key=OPENROUTER_API_KEY,
                    temperature=0.2,
                )
                response = llm.invoke([message])
                prediction_text = response.content
                mark_model_success(model_name)
                logger.info(f"Success with model: {model_name}")
                break
            except Exception as e:
                last_error = e
                error_msg = str(e).lower()
                logger.warning(f"Model {model_name} failed: {type(e).__name__}: {e}")

                if "401" in error_msg or "authentication" in error_msg or "api_key" in error_msg:
                    raise HTTPException(status_code=502, detail="Invalid API key. Check OPENROUTER_API_KEY in backend/.env")

                if "429" in error_msg or "rate" in error_msg:
                    mark_model_failed(model_name)
                    logger.info(f"Rate limited on {model_name}, trying next model...")
                    continue

                if "404" in error_msg or "no endpoints found" in error_msg:
                    mark_model_failed(model_name)
                    logger.info(f"Model {model_name} not available, trying next...")
                    continue

                mark_model_failed(model_name)
                continue

        if prediction_text is None:
            raise HTTPException(status_code=502, detail=f"All free models failed. Last error: {str(last_error)[:200]}")

        prediction_text = response.content

        confidence = 0.0
        explicit_pattern = re.search(r'(?:confidence|probability|confidence level)[:\s]*([0-9]+(?:\.[0-9]+)?)\s*%?', prediction_text, re.IGNORECASE)
        percentage_pattern = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*%', prediction_text)

        try:
            if explicit_pattern:
                confidence = float(explicit_pattern.group(1))
            elif percentage_pattern:
                confidence = float(percentage_pattern.group(1))

            if 0 < confidence <= 1:
                confidence = confidence * 100
        except (ValueError, TypeError):
            confidence = 0.0

        confidence = max(0.0, min(100.0, round(float(confidence), 2)))

        return {
            "status": "success",
            "prediction": prediction_text,
            "confidence": confidence,
            "image_saved": filepath,
            "symptoms_detected": symptoms_list,
            "additional_notes": additionalNotes
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error in /predict/")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during analysis.")

@app.post("/generate-pdf/")
async def generate_pdf(request: Request):
    try:
        try:
            request_data = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON in request body.")

        prediction = request_data.get("prediction")
        if not prediction or not isinstance(prediction, str) or not prediction.strip():
            raise HTTPException(status_code=400, detail="Missing or empty 'prediction' field.")

        image_saved = request_data.get("imageSaved", "")
        symptoms_detected = request_data.get("symptomsDetected", None)
        if symptoms_detected is None:
            symptoms_field = request_data.get("symptoms", [])
            if isinstance(symptoms_field, dict):
                symptoms_detected = [k for k, v in symptoms_field.items() if v]
            elif isinstance(symptoms_field, list):
                symptoms_detected = symptoms_field
            elif isinstance(symptoms_field, str):
                try:
                    parsed = json.loads(symptoms_field)
                    if isinstance(parsed, dict):
                        symptoms_detected = [k for k, v in parsed.items() if v]
                    elif isinstance(parsed, list):
                        symptoms_detected = parsed
                    else:
                        symptoms_detected = [symptoms_field]
                except (json.JSONDecodeError, TypeError):
                    symptoms_detected = [symptoms_field] if symptoms_field else []
            else:
                symptoms_detected = []
        additional_notes = request_data.get("additionalNotes", "")
        status = request_data.get("status", "success")

        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e3a8a'),
            spaceAfter=12,
            alignment=1
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=10,
            spaceBefore=10
        )

        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=8,
            alignment=4
        )

        story.append(Paragraph("PNEUMONIA DETECTION AI", title_style))
        story.append(Paragraph("CNN-Based Chest X-Ray Analysis Report", styles['Heading2']))
        story.append(Spacer(1, 0.2*inch))

        metadata_data = [
            ["Generated Date:", datetime.now().strftime("%B %d, %Y at %H:%M:%S")],
            ["Report Status:", status.upper() if isinstance(status, str) else "UNKNOWN"],
            ["Symptoms Detected:", ", ".join(symptoms_detected) if symptoms_detected else "None reported"],
        ]

        metadata_table = Table(metadata_data, colWidths=[2*inch, 4*inch])
        metadata_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e0e7ff')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#d1d5db')),
        ]))
        story.append(metadata_table)
        story.append(Spacer(1, 0.3*inch))

        story.append(Paragraph("Radiological Assessment", heading_style))

        clean_prediction = prediction.replace("### ", "").replace("## ", "").replace("# ", "").replace("**", "").replace("*", "")
        safe_prediction = xml_escape(clean_prediction)
        story.append(Paragraph(safe_prediction, normal_style))

        story.append(Spacer(1, 0.2*inch))

        if additional_notes:
            story.append(Paragraph("Additional Medical Notes", heading_style))
            safe_notes = xml_escape(str(additional_notes))
            story.append(Paragraph(safe_notes, normal_style))
            story.append(Spacer(1, 0.2*inch))

        story.append(Spacer(1, 0.3*inch))
        footer_text = "WARNING: This is an AI-assisted diagnostic tool. Always consult with qualified healthcare professionals for medical decisions."
        story.append(Paragraph(footer_text, styles['Normal']))
        story.append(Spacer(1, 0.1*inch))
        story.append(Paragraph(f"Report ID: {uuid.uuid4()}", styles['Normal']))

        try:
            doc.build(story)
        except Exception as e:
            logger.error(f"PDF build failed: {e}")
            raise HTTPException(status_code=500, detail="Failed to generate PDF document.")

        pdf_buffer.seek(0)

        return StreamingResponse(
            iter([pdf_buffer.getvalue()]),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=pneumonia-report-{datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error in /generate-pdf/")
        raise HTTPException(status_code=500, detail="An unexpected error occurred while generating the PDF.")