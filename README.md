# Litho Studio

Litho Studio is a local-first photo preparation application for lithophane
printing. It provides photo import and non-destructive image adjustments,
plus generation of a real, watertight flat lithophane mesh and binary STL.
Image processing and geometry generation run locally; no photo is sent to
an external service.

## Requirements

- Python 3.12 or newer
- Windows, macOS, or Linux

## Install and run

### Uruchamianie aplikacji

- **macOS:** otwórz `scripts/Start_Litho_Studio.command`. Skrypt utworzy
  `.venv`, jeśli jeszcze nie istnieje, sprawdzi wymagane pakiety i uruchomi
  aplikację lokalnie w przeglądarce. Terminal pozostaje otwarty podczas pracy.
- **Windows:** otwórz `scripts\Start_Litho_Studio.bat`. Skrypt preferuje
  launcher `py`, tworzy `.venv` tylko wtedy, gdy jej nie ma, sprawdza pakiety
  i uruchamia aplikację lokalnie.
- **Zatrzymanie:** wróć do okna terminala uruchamiającego aplikację i naciśnij
  `Ctrl+C`.
- **Ręczne uruchomienie:** utwórz i aktywuj `.venv`, zainstaluj zależności
  z `requirements.txt`, a następnie uruchom
  `python -m streamlit run app.py --server.address 127.0.0.1`.
- Jeśli macOS blokuje plik `.command`, w Terminalu wykonaj
  `chmod +x scripts/Start_Litho_Studio.command`, a następnie uruchom go
  ponownie. Możesz też kliknąć plik prawym przyciskiem i wybrać **Otwórz**.
  Jeśli Windows wyświetli ostrzeżenie SmartScreen, uruchom skrypt tylko wtedy,
  gdy pochodzi z zaufanego katalogu projektu.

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
Photo presets in the sidebar provide conservative starting adjustments; every
value remains manually editable, and **Przywróć oryginał** resets processing,
flips, and crop settings. The editor shows a before/after comparison.

## Generate a lithophane

1. Adjust and crop the photograph in the existing editor. The generator uses
   the processed grayscale image by default; the original cropped photo is
   also available.
2. In **LITOFANIA 3D**, optionally select an independent geometry preset, then
   set width, thickness range, border, and geometry
   resolution. Height follows the photo aspect ratio by default. If you disable
   that option and choose a mismatched height, the app warns that the image
   will be stretched and requires confirmation.
3. Generate the model, inspect and rotate the 3D preview, then download the STL.

By default, black pixels map to maximum thickness (3.0 mm) and white pixels to
minimum thickness (0.8 mm). The 2.0 mm border is a flat margin at the minimum
thickness. Geometry resolution (default 0.4 mm per sample) controls detail
and mesh size; it is **not** the printer's layer height. A sample limit bounds
memory use, and the interface warns when it reduces mesh detail. The preview
renders the generated mesh without preview simplification. Its neutral
grayscale shading is derived from each vertex's physical thickness to make
the photograph visible; it does not change the mesh or STL.

Photo and geometry presets are independent. Geometry presets are initial,
uncalibrated profiles—not printer-specific recommendations—and should be
evaluated with physical test prints before relying on them.

Mesh checks confirm dimensions, watertightness, consistent face orientation,
positive volume, and non-degenerate triangles. Image and geometry warnings
are useful checks, not guarantees of print success: actual results depend on
the printer, filament, orientation, and slicer settings.

## Tests

Trimesh constructs and validates the mesh; Plotly displays an interactive
preview. Both are installed from `requirements.txt`. Run the synthetic test
suite, including STL export and re-import, with:

```bash
python -m pytest
```

No AI, curved lithophanes, frames, or other product types are included.
