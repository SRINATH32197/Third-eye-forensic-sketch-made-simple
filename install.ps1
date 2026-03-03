# Quick Install Script for ID-DiffSketch Pipeline
# Run this to install all dependencies

Write-Host "Installing ID-DiffSketch Dependencies..." -ForegroundColor Cyan
Write-Host ""

# 1. PyTorch with CUDA 12.1
Write-Host "[1/6] Installing PyTorch with CUDA support..." -ForegroundColor Yellow
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# 2. Diffusion Models
Write-Host "[2/6] Installing diffusion models..." -ForegroundColor Yellow
pip install diffusers transformers accelerate safetensors

# 3. ControlNet
Write-Host "[3/6] Installing ControlNet preprocessors..." -ForegroundColor Yellow
pip install controlnet-aux

# 4. Face Recognition
Write-Host "[4/6] Installing face recognition (InsightFace)..." -ForegroundColor Yellow
pip install insightface onnxruntime-gpu

# 5. Utilities
Write-Host "[5/6] Installing utilities..." -ForegroundColor Yellow
pip install opencv-python Pillow numpy matplotlib

# 6. FAISS
Write-Host "[6/6] Installing FAISS for similarity search..." -ForegroundColor Yellow
pip install faiss-cpu

Write-Host ""
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "1. Add your sketch to the 'input/' folder" -ForegroundColor White
Write-Host "2. Add suspect photos to 'database/images/' folder" -ForegroundColor White
Write-Host "3. Run: python sketch_local.py --help" -ForegroundColor White
