# 🫁 Pneumonia Detection AI System

**CNN-Based Chest X-Ray Analysis Platform**

A full-stack medical diagnostic application that uses deep learning to detect pneumonia from chest X-ray images with high accuracy, confidence scoring, and comprehensive reporting features.

---

## 📋 Project Overview

**Project Type:** Final Year Project  
**Department:** Computer Science  
**Students:** Mohsin Hassan, Kshif Khan  
**Supervisor:** Mr. Ishtiaq Wahid

### Key Features

✅ **CNN-Based Detection** - Deep learning model for pneumonia classification  
✅ **Confidence Scoring** - Displays model prediction confidence (%)  
✅ **Symptom Analysis** - Combine patient symptoms with image analysis  
✅ **Voice Output** - Text-to-speech results announcement  
✅ **Heatmap Visualization** - Highlights affected lung areas  
✅ **PDF Reports** - Generate downloadable reports with QR codes  
✅ **Modern UI** - Clean, professional medical interface  

---

## 🛠️ Tech Stack

### Frontend (✅ COMPLETED)
- **Framework:** Next.js 14.2.3
- **UI Library:** React 18
- **Styling:** Tailwind CSS + shadcn/ui
- **Icons:** Lucide React
- **Voice:** Web Speech API
- **HTTP Client:** Fetch API

### Backend (⚠️ TO BE IMPLEMENTED BY YOU)
- **Language:** Python
- **ML Framework:** PyTorch
- **Web Framework:** You can integrate with Next.js API routes or use separate Python backend
- **Image Processing:** OpenCV, Pillow
- **Text-to-Speech:** pyttsx3 (optional, frontend handles this)
- **PDF Generation:** reportlab
- **QR Code:** qrcode library
- **Dataset:** Kaggle Chest X-ray Dataset

---

## 🚀 Getting Started

### Installation

```bash
# Install dependencies
yarn install

# Run development server
yarn dev

# Build for production
yarn build
yarn start
```

The app will be available at `http://localhost:3000`

---

## 🔌 Backend API Integration Guide

The frontend is ready and expects these API endpoints:

### 1. **POST `/api/predict`** - X-Ray Analysis

**Request:**
```javascript
// FormData with:
{
  xray: File,              // X-ray image file
  symptoms: JSON string,   // {"fever": true, "cough": false, ...}
  additionalNotes: string  // Additional patient notes
}
```

**Response:**
```json
{
  "prediction": "Pneumonia" | "Normal",
  "confidence": 92,  // Number between 0-100
  "heatmapUrl": "/path/to/heatmap.png" | null,
  "timestamp": "2025-01-15T10:30:00Z"
}
```

**Implementation Steps:**
1. Receive X-ray image from frontend
2. Preprocess image (resize, normalize)
3. Load your trained PyTorch CNN model
4. Run inference
5. Generate heatmap using Grad-CAM or similar technique
6. Return prediction with confidence score

**Python Backend Example (FastAPI/Flask):**
```python
import torch
from PIL import Image
import io

@app.post("/api/predict")
async def predict(xray: UploadFile, symptoms: str, additionalNotes: str):
    # Load image
    image_data = await xray.read()
    image = Image.open(io.BytesIO(image_data))
    
    # Preprocess
    image_tensor = preprocess_image(image)
    
    # Load model
    model = torch.load('pneumonia_cnn_model.pth')
    model.eval()
    
    # Predict
    with torch.no_grad():
        output = model(image_tensor)
        confidence = torch.softmax(output, dim=1).max().item() * 100
        prediction = "Pneumonia" if output.argmax() == 1 else "Normal"
    
    # Generate heatmap
    heatmap_url = generate_heatmap(model, image_tensor)
    
    return {
        "prediction": prediction,
        "confidence": round(confidence, 2),
        "heatmapUrl": heatmap_url,
        "timestamp": datetime.now().isoformat()
    }
```

### 2. **POST `/api/generate-pdf`** - Generate Report

**Request:**
```json
{
  "prediction": "Pneumonia",
  "confidence": 92,
  "symptoms": {
    "fever": true,
    "cough": true,
    "shortnessOfBreath": false,
    "chestPain": true,
    "fatigue": true,
    "rapidBreathing": false
  },
  "additionalNotes": "Patient notes..."
}
```

**Response:**
- PDF file as binary blob
- Headers: `Content-Type: application/pdf`

**Implementation Steps:**
1. Receive diagnosis data
2. Create PDF using reportlab
3. Add patient info, prediction, confidence
4. Generate QR code with result URL
5. Include heatmap image if available
6. Return PDF as response

**Python Backend Example:**
```python
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import qrcode
import io

@app.post("/api/generate-pdf")
async def generate_pdf(data: dict):
    buffer = io.BytesIO()
    
    # Create PDF
    p = canvas.Canvas(buffer, pagesize=letter)
    
    # Add content
    p.drawString(100, 750, "Pneumonia Detection Report")
    p.drawString(100, 730, f"Prediction: {data['prediction']}")
    p.drawString(100, 710, f"Confidence: {data['confidence']}%")
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(f"Prediction: {data['prediction']}, Confidence: {data['confidence']}%")
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    
    # Add QR to PDF
    # ... (save qr_img and add to canvas)
    
    p.save()
    buffer.seek(0)
    
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=report.pdf"}
    )
```

### 3. **GET `/api/health`** - Health Check

**Response:**
```json
{
  "status": "ok",
  "message": "Pneumonia Detection API - Ready",
  "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 🧠 CNN Model Integration

### Model Requirements

Your PyTorch CNN model should:
- Accept chest X-ray images (grayscale or RGB)
- Output binary classification: Normal (0) or Pneumonia (1)
- Provide confidence scores (softmax probabilities)
- Support Grad-CAM for heatmap generation

### Recommended Model Architecture

```python
import torch.nn as nn

class PneumoniaCNN(nn.Module):
    def __init__(self):
        super(PneumoniaCNN, self).__init__()
        # Example architecture
        self.conv_layers = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2)
        )
        self.fc_layers = nn.Sequential(
            nn.Flatten(),
            nn.Linear(128 * 28 * 28, 512),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(512, 2)  # Binary classification
        )
    
    def forward(self, x):
        x = self.conv_layers(x)
        x = self.fc_layers(x)
        return x
```

### Dataset
- **Source:** Kaggle Chest X-Ray Images (Pneumonia)
- **Training:** Train your model on labeled X-ray images
- **Validation:** Achieve >90% accuracy as per project requirements

---

## 📁 Project Structure

```
/app
├── app/
│   ├── api/
│   │   └── [[...path]]/
│   │       └── route.js          # API endpoints (implement your logic here)
│   ├── globals.css               # Global styles
│   ├── layout.js                 # App layout
│   └── page.js                   # Main frontend page
├── components/
│   └── ui/                       # shadcn/ui components (pre-built)
├── lib/
│   └── utils.js                  # Utility functions
├── public/                       # Static assets
├── package.json                  # Dependencies
└── README.md                     # This file
```

---

## 🎨 Frontend Features

### 1. Image Upload
- Drag & drop or click to upload
- Preview uploaded X-ray
- Supports JPG, PNG formats
- Client-side validation

### 2. Symptom Input
- Checkbox selection for common symptoms:
  - Fever
  - Cough
  - Shortness of Breath
  - Chest Pain
  - Fatigue
  - Rapid Breathing
- Additional notes textarea

### 3. Analysis & Results
- Real-time prediction display
- Confidence percentage with progress bar
- Color-coded alerts (Red for Pneumonia, Green for Normal)
- Heatmap visualization (when provided by backend)

### 4. Voice Output
- Toggle voice announcements
- Uses browser's Web Speech API
- Announces prediction results automatically

### 5. PDF Report Generation
- Download diagnosis reports
- Includes all analysis data
- QR code generation (backend responsibility)

---

## 🔧 Backend Setup Options

### Option 1: Integrated Next.js API (Recommended)

Use the existing `/app/app/api/[[...path]]/route.js` file:
- Keep Python ML model separate
- Call Python service from Node.js using child_process or HTTP
- Simpler deployment

### Option 2: Separate Python Backend

Run Python backend separately (e.g., FastAPI):
```bash
# Python backend on port 8000
uvicorn main:app --port 8000

# Update frontend to call http://localhost:8000/api/*
```

Update fetch URLs in `/app/app/page.js`:
```javascript
const response = await fetch('http://localhost:8000/api/predict', {...})
```

---

## 🧪 Testing Your Backend

### 1. Test Prediction Endpoint

```bash
curl -X POST http://localhost:3000/api/predict \
  -F "xray=@test_xray.jpg" \
  -F "symptoms={\"fever\":true,\"cough\":true}" \
  -F "additionalNotes=Patient has been coughing for 3 days"
```

### 2. Test PDF Generation

```bash
curl -X POST http://localhost:3000/api/generate-pdf \
  -H "Content-Type: application/json" \
  -d '{
    "prediction": "Pneumonia",
    "confidence": 92,
    "symptoms": {"fever": true, "cough": true},
    "additionalNotes": "Test notes"
  }' \
  --output report.pdf
```

### 3. Frontend Testing

1. Navigate to `http://localhost:3000`
2. Upload a chest X-ray image
3. Select symptoms
4. Click "Analyze X-Ray"
5. View results and download PDF

---

## 📊 Expected Performance

- **Accuracy:** >90% (as per project objectives)
- **Response Time:** <5 seconds for prediction
- **Confidence:** Display model certainty level
- **UI/UX:** Modern, professional medical interface

---

## 🚧 Implementation Checklist

### Backend Implementation Tasks

- [ ] Set up Python environment (PyTorch, OpenCV, etc.)
- [ ] Download and prepare Kaggle chest X-ray dataset
- [ ] Train CNN model for pneumonia detection
- [ ] Achieve >90% validation accuracy
- [ ] Implement image preprocessing pipeline
- [ ] Create prediction API endpoint
- [ ] Implement Grad-CAM for heatmap generation
- [ ] Set up PDF generation with reportlab
- [ ] Implement QR code generation
- [ ] Test API endpoints with frontend
- [ ] Handle error cases and edge cases
- [ ] Optimize model inference speed
- [ ] Add logging and monitoring

### Optional Enhancements

- [ ] Multi-disease detection (COVID-19, Tuberculosis)
- [ ] Patient record management system
- [ ] Cloud deployment (AWS, Azure, GCP)
- [ ] Authentication and authorization
- [ ] Database for storing patient history
- [ ] Email notification system
- [ ] Mobile responsive improvements
- [ ] Accessibility features (WCAG compliance)

---

## 📦 Required Python Libraries

```bash
# Create requirements.txt
torch>=2.0.0
torchvision>=0.15.0
opencv-python>=4.8.0
Pillow>=10.0.0
reportlab>=4.0.0
qrcode>=7.4.0
numpy>=1.24.0
pandas>=2.0.0
scikit-learn>=1.3.0
fastapi>=0.100.0  # If using separate backend
uvicorn>=0.23.0   # If using separate backend
python-multipart>=0.0.6
```

Install:
```bash
pip install -r requirements.txt
```

---

## 🎯 API Response Examples

### Successful Prediction
```json
{
  "prediction": "Pneumonia",
  "confidence": 94.5,
  "heatmapUrl": "/static/heatmaps/abc123.png",
  "timestamp": "2025-01-15T14:30:00Z",
  "metadata": {
    "modelVersion": "v1.0",
    "processingTime": "2.3s"
  }
}
```

### Normal Result
```json
{
  "prediction": "Normal",
  "confidence": 97.2,
  "heatmapUrl": null,
  "timestamp": "2025-01-15T14:35:00Z"
}
```

### Error Response
```json
{
  "error": "Invalid image format",
  "message": "Please upload a valid chest X-ray image (JPG or PNG)",
  "timestamp": "2025-01-15T14:40:00Z"
}
```

---

## 🔐 Important Notes

### Medical Disclaimer
⚠️ **This is an AI-assisted diagnostic tool for educational purposes.**  
**Always consult qualified healthcare professionals for medical decisions.**

### Data Privacy
- Handle patient data securely
- Comply with HIPAA/medical data regulations
- Don't store sensitive information without proper consent
- Implement proper authentication for production use

### Model Limitations
- Model accuracy depends on training data quality
- May not detect all pneumonia types
- False positives/negatives are possible
- Regular model updates and retraining recommended

---

## 📞 Support & Contact

**Project Team:**
- Mohsin Hassan
- Kshif Khan

**Supervisor:**
- Mr. Ishtiaq Wahid

**Department:** Computer Science

---

## 🎓 Academic Context

This project represents:
- **Final Year Project** demonstrating full-stack AI application development
- **Real-world Problem Solving** addressing pneumonia diagnosis challenges
- **Technology Integration** combining CNN, web development, and medical imaging
- **Innovation** in healthcare automation and smart medical diagnosis

---

## 📝 License

Academic Project - Final Year Computer Science

---

## 🚀 Next Steps

1. **Start Backend Development:** Focus on CNN model training first
2. **Test API Integration:** Use the mock responses to test frontend
3. **Iterate:** Improve model accuracy and add features
4. **Deploy:** Consider cloud deployment for hospital use

**Frontend is ready! Now build your amazing backend! 🎉**

---

*A Step Toward Smart Medical Diagnosis* 🫁💙
