# Litho Studio

Litho Studio is a local-first photo preparation application for lithophane
printing. Phase 1 provides photo import, non-destructive crop and image
adjustments, and a grayscale preview. The image-processing core runs locally;
no photo is sent to a service.

## Requirements

- Python 3.12 or newer
- Windows, macOS, or Linux

## Install and run

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell prevents environment activation, run the app with
`.\.venv\Scripts\python.exe -m streamlit run app.py` after installing
dependencies with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

### macOS (Terminal)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit opens the local application in your browser. Upload a JPG, JPEG, or
PNG, then use the sidebar for image adjustments and the crop controls for
aspect ratio, crop size, and position. The original upload remains unchanged.

## Tests

```bash
python -m pytest
```

## Phase 1 scope

- Local JPEG/PNG upload with image dimensions and available EXIF metadata.
- Reversible crop, flips, brightness, contrast, gamma, exposure, sharpness,
  blur, noise reduction, grayscale modes, and negative.
- Side-by-side original and processed previews, plus processed PNG download.

Lithophane mesh generation, 3D visualization, quality analysis, and AI advice
are planned for later phases and are intentionally not part of this release.
