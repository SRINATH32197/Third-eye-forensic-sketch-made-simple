@echo off
REM Quick Start Example for ID-DiffSketch Pipeline

echo ================================================
echo ID-DiffSketch Pipeline - Quick Start Example
echo ================================================
echo.

REM 1. Generate faces from sketch
echo [1/3] Generating faces from sketch...
python sketch_local.py generate ^
  --sketch input/sketch.jpg ^
  --output generated_faces/ ^
  --gender male ^
  --num-variations 4

echo.
echo ================================================
echo.

REM 2. Build database
echo [2/3] Building face database...
python sketch_local.py build-db ^
  --photos database/images/ ^
  --index database/index/

echo.
echo ================================================
echo.

REM 3. Match faces
echo [3/3] Matching faces against database...
python sketch_local.py match ^
  --query generated_faces/face_1_refined.jpg ^
  --database database/index/ ^
  --top-k 5 ^
  --output results/

echo.
echo ================================================
echo Pipeline Complete!
echo Check results/ folder for matches
echo ================================================
pause
