# 🔌 Backend Integration Quick Start Guide

This guide will help you integrate your Python CNN model with the Next.js frontend.

---

## 🎯 Two Integration Approaches

### Approach 1: Python Service + Next.js API Proxy (Recommended)

**Architecture:**
```
Frontend → Next.js API Routes → Python Service → CNN Model
```

**Advantages:**
- Separation of concerns
- Python stays in Python ecosystem
- Easy to scale and deploy separately
- Better for ML workloads

### Approach 2: Direct Next.js API with Python Bridge

**Architecture:**
```
Frontend → Next.js API Routes → child_process/spawn → Python Script
```

**Advantages:**
- Single deployment
- Simpler for small projects
- No separate backend server

---

## 🚀 Quick Start: Approach 1 (Recommended)

### Step 1: Create Python FastAPI Backend

Create `/backend/main.py`:

```python
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import torch
import torchvision.transforms as transforms
from PIL import Image
import io
import json
from datetime import datetime
import numpy as np
import cv2
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import qrcode

app = FastAPI(title="Pneumonia Detection API")

# Enable CORS for Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load your trained model
MODEL_PATH = "models/pneumonia_cnn.pth"
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

class PneumoniaCNN(torch.nn.Module):
    # Your model architecture here
    pass

model = PneumoniaCNN()
model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
model.eval()

# Image preprocessing
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.Grayscale(num_output_channels=3),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

def generate_heatmap(image, model):
    """Generate Grad-CAM heatmap"""
    # Implement Grad-CAM here
    # Return base64 encoded heatmap or save and return URL
    pass

@app.post("/api/predict")
async def predict_pneumonia(
    xray: UploadFile = File(...),
    symptoms: str = Form(...),
    additionalNotes: str = Form(...)
):
    try:
        # Read and preprocess image
        image_data = await xray.read()
        image = Image.open(io.BytesIO(image_data))
        image_tensor = transform(image).unsqueeze(0).to(device)
        
        # Parse symptoms
        symptoms_dict = json.loads(symptoms)
        
        # Run prediction
        with torch.no_grad():
            output = model(image_tensor)
            probabilities = torch.softmax(output, dim=1)
            confidence = probabilities.max().item() * 100
            prediction_idx = output.argmax().item()
            prediction = "Pneumonia" if prediction_idx == 1 else "Normal"
        
        # Generate heatmap (optional)
        heatmap_url = None
        if prediction == "Pneumonia":
            heatmap_url = generate_heatmap(image, model)
        
        return {
            "prediction": prediction,
            "confidence": round(confidence, 2),
            "heatmapUrl": heatmap_url,
            "timestamp": datetime.now().isoformat(),
            "metadata": {
                "symptoms": symptoms_dict,
                "additionalNotes": additionalNotes
            }
        }
    
    except Exception as e:
        return {"error": str(e)}, 500

@app.post("/api/generate-pdf")
async def generate_pdf_report(data: dict):
    try:
        buffer = io.BytesIO()
        
        # Create PDF
        c = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        
        # Title
        c.setFont("Helvetica-Bold", 24)
        c.drawString(100, height - 100, "Pneumonia Detection Report")
        
        # Results
        c.setFont("Helvetica", 14)
        y_position = height - 150
        
        c.drawString(100, y_position, f"Prediction: {data['prediction']}")
        y_position -= 30
        c.drawString(100, y_position, f"Confidence: {data['confidence']}%")
        y_position -= 30
        
        # Symptoms
        c.drawString(100, y_position, "Symptoms:")
        y_position -= 20
        c.setFont("Helvetica", 12)
        for symptom, value in data['symptoms'].items():
            if value:
                c.drawString(120, y_position, f"✓ {symptom.replace('_', ' ').title()}")
                y_position -= 18
        
        y_position -= 20
        c.setFont("Helvetica", 14)
        c.drawString(100, y_position, "Additional Notes:")
        y_position -= 20
        c.setFont("Helvetica", 12)
        c.drawString(120, y_position, data.get('additionalNotes', 'None'))
        
        # Generate QR Code
        y_position -= 50
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(f"Prediction: {data['prediction']}, Confidence: {data['confidence']}%")
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        # Save QR code temporarily
        qr_path = "/tmp/qr_code.png"
        qr_img.save(qr_path)
        c.drawImage(qr_path, 100, y_position - 150, width=150, height=150)
        
        # Timestamp
        c.setFont("Helvetica", 10)
        c.drawString(100, 50, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        c.save()
        buffer.seek(0)
        
        return StreamingResponse(
            io.BytesIO(buffer.getvalue()),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=pneumonia_report.pdf"}
        )
    
    except Exception as e:
        return {"error": str(e)}, 500

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "message": "Pneumonia Detection API is running",
        "model_loaded": model is not None,
        "device": str(device),
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Step 2: Install Python Dependencies

Create `/backend/requirements.txt`:

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6
torch>=2.0.0
torchvision>=0.15.0
Pillow>=10.0.0
opencv-python>=4.8.0
reportlab>=4.0.0
qrcode[pil]>=7.4.0
numpy>=1.24.0
```

Install:
```bash
cd backend
pip install -r requirements.txt
```

### Step 3: Run Python Backend

```bash
cd backend
python main.py
# or
uvicorn main:app --reload --port 8000
```

### Step 4: Update Next.js API Routes to Proxy

Update `/app/app/api/[[...path]]/route.js`:

```javascript
import { NextResponse } from 'next/server'

const PYTHON_BACKEND_URL = process.env.PYTHON_BACKEND_URL || 'http://localhost:8000'

export async function POST(request) {
  const pathname = new URL(request.url).pathname

  // Proxy to Python backend
  if (pathname === '/api/predict') {
    try {
      const formData = await request.formData()
      
      // Forward to Python service
      const response = await fetch(`${PYTHON_BACKEND_URL}/api/predict`, {
        method: 'POST',
        body: formData
      })

      const data = await response.json()
      return NextResponse.json(data)
    } catch (error) {
      console.error('Prediction error:', error)
      return NextResponse.json(
        { error: 'Failed to analyze X-ray' },
        { status: 500 }
      )
    }
  }

  if (pathname === '/api/generate-pdf') {
    try {
      const body = await request.json()
      
      const response = await fetch(`${PYTHON_BACKEND_URL}/api/generate-pdf`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      })

      const blob = await response.blob()
      return new NextResponse(blob, {
        headers: {
          'Content-Type': 'application/pdf',
          'Content-Disposition': 'attachment; filename=report.pdf'
        }
      })
    } catch (error) {
      console.error('PDF generation error:', error)
      return NextResponse.json(
        { error: 'Failed to generate PDF report' },
        { status: 500 }
      )
    }
  }

  if (pathname === '/api/health') {
    try {
      const response = await fetch(`${PYTHON_BACKEND_URL}/api/health`)
      const data = await response.json()
      return NextResponse.json(data)
    } catch (error) {
      return NextResponse.json(
        { status: 'error', message: 'Python backend not available' },
        { status: 503 }
      )
    }
  }

  return NextResponse.json({ error: 'Not found' }, { status: 404 })
}

export async function GET(request) {
  const pathname = new URL(request.url).pathname

  if (pathname === '/api/health') {
    try {
      const response = await fetch(`${PYTHON_BACKEND_URL}/api/health`)
      const data = await response.json()
      return NextResponse.json(data)
    } catch (error) {
      return NextResponse.json({
        status: 'frontend_ok',
        backend_status: 'unavailable',
        message: 'Next.js is running, Python backend not connected'
      })
    }
  }

  return NextResponse.json({ error: 'Not found' }, { status: 404 })
}
```

### Step 5: Add Environment Variable

Create or update `/app/.env`:

```bash
# Existing variables...
PYTHON_BACKEND_URL=http://localhost:8000
```

---

## 🧠 CNN Model Training Guide

### Kaggle Dataset Setup

1. **Download Dataset:**
   ```bash
   kaggle datasets download -d paultimothymooney/chest-xray-pneumonia
   unzip chest-xray-pneumonia.zip -d data/
   ```

2. **Dataset Structure:**
   ```
   data/
   ├── train/
   │   ├── NORMAL/
   │   └── PNEUMONIA/
   ├── test/
   │   ├── NORMAL/
   │   └── PNEUMONIA/
   └── val/
       ├── NORMAL/
       └── PNEUMONIA/
   ```

### Training Script Example

Create `/backend/train_model.py`:

```python
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from tqdm import tqdm

# Hyperparameters
BATCH_SIZE = 32
EPOCHS = 10
LEARNING_RATE = 0.001
IMG_SIZE = 224

# Data transforms
train_transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(10),
    transforms.Grayscale(num_output_channels=3),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

val_transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.Grayscale(num_output_channels=3),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

# Load datasets
train_dataset = datasets.ImageFolder('data/train', transform=train_transform)
val_dataset = datasets.ImageFolder('data/val', transform=val_transform)
test_dataset = datasets.ImageFolder('data/test', transform=val_transform)

train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)
test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False)

# Model (using pre-trained ResNet18)
model = models.resnet18(pretrained=True)
model.fc = nn.Linear(model.fc.in_features, 2)  # Binary classification

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = model.to(device)

# Loss and optimizer
criterion = nn.CrossEntropyLoss()
optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)

# Training loop
def train_epoch(model, loader, criterion, optimizer, device):
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0
    
    for images, labels in tqdm(loader, desc="Training"):
        images, labels = images.to(device), labels.to(device)
        
        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()
        
        running_loss += loss.item()
        _, predicted = outputs.max(1)
        total += labels.size(0)
        correct += predicted.eq(labels).sum().item()
    
    return running_loss / len(loader), 100. * correct / total

def validate(model, loader, criterion, device):
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0
    
    with torch.no_grad():
        for images, labels in tqdm(loader, desc="Validation"):
            images, labels = images.to(device), labels.to(device)
            outputs = model(images)
            loss = criterion(outputs, labels)
            
            running_loss += loss.item()
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()
    
    return running_loss / len(loader), 100. * correct / total

# Training
best_acc = 0
for epoch in range(EPOCHS):
    print(f"\\nEpoch {epoch+1}/{EPOCHS}")
    
    train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, device)
    val_loss, val_acc = validate(model, val_loader, criterion, device)
    
    print(f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%")
    print(f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.2f}%")
    
    # Save best model
    if val_acc > best_acc:
        best_acc = val_acc
        torch.save(model.state_dict(), 'models/pneumonia_cnn_best.pth')
        print(f"Model saved! Best accuracy: {best_acc:.2f}%")

# Test
test_loss, test_acc = validate(model, test_loader, criterion, device)
print(f"\\nTest Accuracy: {test_acc:.2f}%")
```

Run training:
```bash
python backend/train_model.py
```

---

## 🎨 Grad-CAM Heatmap Implementation

Create `/backend/gradcam.py`:

```python
import torch
import torch.nn.functional as F
import numpy as np
import cv2

class GradCAM:
    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        
        # Register hooks
        target_layer.register_forward_hook(self.save_activation)
        target_layer.register_full_backward_hook(self.save_gradient)
    
    def save_activation(self, module, input, output):
        self.activations = output.detach()
    
    def save_gradient(self, module, grad_input, grad_output):
        self.gradients = grad_output[0].detach()
    
    def __call__(self, x, class_idx=None):
        # Forward pass
        output = self.model(x)
        
        if class_idx is None:
            class_idx = output.argmax(dim=1).item()
        
        # Backward pass
        self.model.zero_grad()
        class_loss = output[:, class_idx]
        class_loss.backward()
        
        # Generate heatmap
        gradients = self.gradients[0]
        activations = self.activations[0]
        
        weights = torch.mean(gradients, dim=(1, 2))
        cam = torch.zeros(activations.shape[1:], dtype=torch.float32)
        
        for i, w in enumerate(weights):
            cam += w * activations[i]
        
        cam = F.relu(cam)
        cam = cam.cpu().numpy()
        cam = cv2.resize(cam, (224, 224))
        cam = (cam - cam.min()) / (cam.max() - cam.min())
        
        return cam, class_idx

def generate_heatmap(model, image_tensor, original_image):
    """
    Generate and overlay heatmap on original X-ray image
    """
    # Get the last convolutional layer
    # For ResNet18: model.layer4[-1]
    target_layer = model.layer4[-1]
    
    # Create GradCAM
    gradcam = GradCAM(model, target_layer)
    
    # Generate heatmap
    heatmap, pred_class = gradcam(image_tensor)
    
    # Convert to color map
    heatmap_colored = cv2.applyColorMap(np.uint8(255 * heatmap), cv2.COLORMAP_JET)
    
    # Resize original image
    original_resized = cv2.resize(np.array(original_image), (224, 224))
    if len(original_resized.shape) == 2:
        original_resized = cv2.cvtColor(original_resized, cv2.COLOR_GRAY2BGR)
    
    # Overlay
    overlay = cv2.addWeighted(original_resized, 0.6, heatmap_colored, 0.4, 0)
    
    return overlay
```

---

## 🧪 Testing Your Integration

### 1. Test Python Backend Directly

```bash
# Terminal 1: Start Python backend
cd backend
python main.py

# Terminal 2: Test with curl
curl -X POST http://localhost:8000/api/predict \
  -F "xray=@test_xray.jpg" \
  -F "symptoms={\"fever\":true,\"cough\":true}" \
  -F "additionalNotes=Test patient"
```

### 2. Test Next.js Frontend

```bash
# Terminal 1: Python backend (port 8000)
cd backend
python main.py

# Terminal 2: Next.js frontend (port 3000)
cd /app
yarn dev

# Open browser: http://localhost:3000
```

### 3. End-to-End Test

1. Open `http://localhost:3000`
2. Upload a chest X-ray image
3. Select symptoms
4. Click "Analyze X-Ray"
5. Check:
   - Prediction appears
   - Confidence percentage shows
   - Heatmap displays (if available)
   - Voice output works (if enabled)
6. Click "Download PDF Report"
7. Verify PDF downloads correctly

---

## 🐛 Troubleshooting

### Issue: CORS Error
**Solution:** Ensure Python backend has CORS middleware enabled:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Issue: Model Not Loading
**Solution:** Check model path and ensure model file exists:
```python
import os
MODEL_PATH = "models/pneumonia_cnn.pth"
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"Model not found at {MODEL_PATH}")
```

### Issue: PDF Not Downloading
**Solution:** Check response headers:
```python
return StreamingResponse(
    buffer,
    media_type="application/pdf",
    headers={"Content-Disposition": "attachment; filename=report.pdf"}
)
```

### Issue: Low Model Accuracy
**Solutions:**
- Train for more epochs
- Use data augmentation
- Try different architectures (ResNet50, DenseNet)
- Adjust learning rate
- Use class weights for imbalanced dataset

---

## 📊 Performance Optimization

### 1. Model Optimization
```python
# Use TorchScript for faster inference
model = torch.jit.script(model)

# Use half precision (if GPU supports)
model = model.half()
```

### 2. Caching
```python
from functools import lru_cache

@lru_cache(maxsize=100)
def load_model():
    model = PneumoniaCNN()
    model.load_state_dict(torch.load(MODEL_PATH))
    return model
```

### 3. Async Processing
```python
import asyncio

async def process_image_async(image):
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, process_image, image)
    return result
```

---

## 🚀 Deployment Considerations

### Docker Setup

Create `/backend/Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

Create `/docker-compose.yml`:
```yaml
version: '3.8'

services:
  frontend:
    build: ./app
    ports:
      - "3000:3000"
    environment:
      - PYTHON_BACKEND_URL=http://backend:8000
    depends_on:
      - backend

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend/models:/app/models
```

Run:
```bash
docker-compose up
```

---

## ✅ Final Checklist

- [ ] Python backend running on port 8000
- [ ] Next.js frontend running on port 3000
- [ ] CNN model trained and saved
- [ ] Model accuracy >90%
- [ ] Prediction API working
- [ ] PDF generation working
- [ ] Heatmap generation working
- [ ] Voice output functional
- [ ] Error handling implemented
- [ ] CORS configured correctly
- [ ] All symptoms being captured
- [ ] PDF includes QR code
- [ ] Frontend-backend communication successful

---

## 🎉 You're Ready!

Your frontend is fully functional. Now:
1. Train your CNN model
2. Set up Python backend
3. Connect them together
4. Test end-to-end
5. Show your amazing project!

**Good luck with your final year project! 🫁💙**
