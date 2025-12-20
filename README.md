# 2D Fabric Mesh Generation

This project provides utilities to generate and process high-quality triangle meshes for 2D fabrics. The first utility focuses on cleaning up STL files exported from CAD (e.g., SolidWorks) where the mesh lies on the XY plane but vertex `z` values are very small non-zero numbers due to export precision. The script flattens the geometry by setting all vertex `z` coordinates to `0` and saves the cleaned STL.

## Features
- Flatten STL vertex `z` coordinates to exactly `0` (assumes fabric on the XY plane)
- Supports ASCII and binary STL via `numpy-stl`
- Recomputes face normals after flattening
- Simple CLI for batch processing

## Project Structure
- `src/`: Python scripts and modules
- `data/<fabric>/source/`: Original CAD exports (e.g., SolidWorks STL) per fabric
- `data/<fabric>/intermediate/`: In-progress results (flattened, pre-resampling) per fabric
- `data/<fabric>/final/`: Final, polished outputs per fabric
- `tests/`: Quick verification scripts and samples (optional)

## Requirements
- Python 3.9+
- `numpy-stl` and `numpy`

## Setup (Conda)
```cmd
cd c:\Users\ktang\ws\mesh_generation
conda env create -n meshgen -f environment.yml
conda activate meshgen
```

Alternatively, create manually:
```cmd
cd c:\Users\ktang\ws\mesh_generation
conda create -n meshgen python=3.11 -y
conda activate meshgen
pip install -r requirements.txt
```

## Setup (Virtualenv)
```cmd
cd c:\Users\ktang\ws\mesh_generation
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage
**Step 1 — Flatten (Z → 0 on XY plane)**
```cmd
python src\step1_flatten_stl.py -f collar_fabric
```
Behavior:
- Finds the newest STL in `data\<fabric>\source` (if `--input` not given), renames it to `<fabric>.stl`.
- Flattens Z and writes `data\<fabric>\intermediate\flat_<fabric>.stl` by default (or to `-o`).
- Automatically verifies that all vertex z-values are exactly zero.

Optional arguments:
```cmd
python src\step1_flatten_stl.py -f <fabric> -i path\to\input.stl -o path\to\output.stl
```

**Step 2 — Remesh in MeshLab (Isotropic Explicit Remeshing)**
1) Open `data\<fabric>\intermediate\flat_<fabric>.stl` in MeshLab.
2) Go to `Filters -> Remeshing -> Remeshing: Isotropic Explicit Remeshing`.
3) Choose your target parameters (e.g., target edge length or face count) and apply.
4) Export the remeshed result as:
```text
data\<fabric>\final\remesh_<fabric>.stl
```

Tip: Keep `flat_*.stl` as your pristine intermediate and store MeshLab outputs as `remesh_*.stl` in `final`.

**Step 3 — Visualize (preview or inspect)**
```cmd
python src\step3_visualize.py -f collar_fabric
```
Behavior:
- Looks for `data\<fabric>\final\remesh_<fabric>.stl` by default; falls back to newest STL in the fabric’s `final`, then to `intermediate`.
- Shows an interactive 3D view.
- To save a PNG preview instead of showing a window:
```cmd
python src\step3_visualize.py -f collar_fabric --no-show -s data\collar_fabric\final\preview_collar_fabric.png
```

2D mode with indices (projected to XY):
```cmd
python src\step3_visualize.py -f collar_fabric --mode 2d
```
Options:
- `--index-type vertex|face` (default `vertex`): label vertex indices or face (triangle) indices
- `--no-index`: hide indices
- `--start <n>`: start index labeling from n (default 0)
- `--limit <k>`: label at most k items (default 1000)
- `--vertex-decimals <d>`: rounding precision to merge duplicate vertices (default 6)

## Notes
- This tool assumes the fabric mesh lies on the XY plane and that any non-zero `z` values are due to precision noise.
- Normals are recomputed after flattening to keep the STL consistent.
- Both ASCII and binary STL are supported by `numpy-stl`.
 - Default output paths are designed to keep intermediate vs final artifacts organized, per fabric.

## Troubleshooting
- If you see import errors, ensure the virtual environment is activated and dependencies are installed.
- For very large files, the operation is in-memory; ensure you have sufficient RAM.

## Next Steps
- Mesh quality improvement (edge length regularization, smoothing)
- Constraints for borders and holes
- Export to other 2D-friendly formats
 - MeshLab resampling integration or scripted pipeline

**Step 4 — Export OBJ (from final STL)**
```cmd
python src\step4_export_obj.py -f collar_fabric
```
Behavior:
- Defaults to `data\<fabric>\final\remesh_<fabric>.stl`; falls back to newest STL in `final`, then `intermediate`.
- Converts units from millimeters to meters by default.
- Writes OBJ to `data\<fabric>\final\obj_<fabric>.obj` by default.
- Deduplicates vertices with rounding (default 6 decimals) to merge shared vertices.

Options:
```cmd
python src\step4_export_obj.py -f <fabric> -i path\to\mesh.stl -o path\to\out.obj --vertex-decimals 8 --from-units mm --to-units m
```
If `-f` is omitted, you must provide `-i`. Without `-f`, the default output is alongside the input STL with `.obj` extension.
