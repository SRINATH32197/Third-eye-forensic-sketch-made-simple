# Sketch-to-Face Matching System

![Status](https://img.shields.io/badge/status-ready-success)
![Python](https://img.shields.io/badge/python-3.8+-blue)
![AI](https://img.shields.io/badge/AI-powered-purple)

**AI-powered forensic sketch-to-photo matching system with beautiful web UI.**

---

## 🚀 Quick Start

### **Option 1: Web Application (Recommended)**

1. **Start the server:**
```powershell
python api.py
```

2. **Open your browser:**
```
http://localhost:8000/static/index.html
```

3. **Use the interface:**
   - Upload a sketch
   - Upload suspect photos
   - Click "Run Pipeline"
   - View results!

### **Option 2: Command Line**

```powershell
python orchestrator.py \
  --sketch input/sketch.jpg \
  --database database/images/ \
  --output results/ \
  --num-variations 4 \
  --gender male \
  --top-k 5
```

---

## 📋 What You Have

### **1. Orchestrator Pipeline** (`orchestrator.py`)
Unified pipeline that runs all 3 stages:
- ✅ Generate photorealistic faces from sketch
- ✅ Build face recognition database
- ✅ Match and rank suspects

### **2. FastAPI Backend** (`api.py`)
Production-ready REST API:
- `/api/upload-sketch` - Upload sketch images
- `/api/upload-suspects` - Upload suspect photos
- `/api/run-pipeline` - Execute full pipeline
- `/api/results/{job_id}` - Get results
- `/api/database/status` - Check database

### **3. Web UI** (`static/index.html`)
Modern, beautiful interface:
- 🎨 Dark theme with glassmorphism
- 📸 Drag & drop uploads
- 📊 Real-time progress
- 🎯 Interactive result visualization
- 📱 Responsive design

---

## 🎯 How It Works

```
Sketch Input → ControlNet → Stable Diffusion → img2img Refinement
                                                       ↓
                                              4 Photorealistic Faces
                                                       ↓
Suspect Photos → ArcFace → Face Embeddings → FAISS Index
                                                       ↓
                                              Similarity Matching
                                                       ↓
                                              Ranked Results + Visualizations
```

---

## 📦 Installation

**Requirements:**
- Python 3.8+
- CUDA GPU (recommended, CPU works but slow)
- ~15 GB disk space for models
- Microsoft Visual C++ Build Tools (for InsightFace)

**Install dependencies:**
```powershell
pip install -r requirements.txt
```

**Note:** InsightFace requires C++ Build Tools.  
If installation fails, see [INSIGHTFACE_FIX.md](INSIGHTFACE_FIX.md)

---

## 📂 Project Structure

```
e:/final year/
├── orchestrator.py              # Unified pipeline runner
├── api.py                       # FastAPI backend server
├── sketch_local.py              # Original CLI (3 separate commands)
├── sketch_generate_only.py      # Face generation only (no InsightFace)
├── static/
│   └── index.html               # Web UI
├── uploads/                     # API uploads (auto-created)
├── database/
│   └── images/                  # Suspect photos database
├── results/                     # Pipeline results (auto-created)
│   └── {job_id}/
│       ├── results.json
│       ├── generated_face_*.jpg
│       ├── best_match_visualization.png
│       └── all_generated_faces.png
├── requirements.txt
├── QUICKSTART.md               # Detailed usage guide
├── SETUP_GUIDE.md              # Installation & troubleshooting
└── README.md                   # This file
```

---

## 🎨 Features

### **AI Models:**
- **ControlNet 1.1 Lineart** - Sketch-guided generation
- **Stable Diffusion 1.5** - High-quality face synthesis
- **ArcFace (buffalo_l)** - State-of-the-art face recognition
- **FAISS** - Billion-scale similarity search

### **Pipeline Features:**
- Multi-variation face generation (1-8 faces)
- Gender-specific prompts
- img2img refinement for photorealism
- Automatic face detection & alignment
- Cosine similarity matching
- Top-K results with confidence scores
- Beautiful visualizations

### **UI Features:**
- Intuitive drag & drop interface
- Real-time database status
- Progress tracking
- Interactive result gallery
- Similarity bars & rankings
- Job history management

---

## 📊 Example Results

**Input:** Hand-drawn sketch  
**Output:** 4 photorealistic face variations  
**Matching:** Top 5 most similar suspects with similarity scores  

See `results/` folder for examples after running the pipeline.

---

## ⚡ Performance

| Hardware | Generation Time | Matching Time |
|----------|-----------------|---------------|
| **RTX 4090** | ~2-3 min | <1 sec |
| **RTX 3060** | ~4-6 min | <1 sec |
| **CPU** | ~40-60 min ⚠️ | ~5 sec |

*For 4 face variations + 100 suspects*

---

## 🔧 API Documentation

Once the server is running, visit:
- **API Docs:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

---

## 📖 Usage Examples

### **Web UI Workflow:**
```
1. Start API: python api.py
2. Open: http://localhost:8000/static/index.html
3. Upload sketch (drag & drop)
4. Upload suspects (multiple files)
5. Configure settings
6. Run pipeline
7. View results!
```

### **CLI Workflow:**
```powershell
# Option A: Orchestrator (all-in-one)
python orchestrator.py --sketch input/sketch.jpg --database database/images/

# Option B: Step-by-step
python sketch_local.py generate --sketch input/sketch.jpg
python sketch_local.py build-db --photos database/images/
python sketch_local.py match --query generated_faces/face_1_refined.jpg
```

---

## 🐛 Troubleshooting

**InsightFace won't install?**
→ See `INSIGHTFACE_FIX.md` - Need C++ Build Tools

**API won't start?**
```powershell
pip install fastapi uvicorn python-multipart
```

**No GPU detected?**
- Check CUDA installation: `nvidia-smi`
- Pipeline works on CPU (just slower)

**Web UI can't connect?**
- Ensure API is running: `http://localhost:8000`
- Check firewall settings

---

## 🎓 Credits

**Models:**
- ControlNet by @lllyasviel
- Stable Diffusion by @stability-ai
- InsightFace by @deepinsight

**Technologies:**
- PyTorch, Diffusers, Transformers
- FastAPI, Uvicorn
- FAISS, OpenCV, Pillow

---

## 📄 License

MIT License - See LICENSE file for details.

---

## 🚀 Get Started Now!

```powershell
# Start the web application
python api.py

# Then open: http://localhost:8000/static/index.html
```

**For detailed instructions, see [QUICKSTART.md](QUICKSTART.md)**

---

Made with ❤️ using AI
