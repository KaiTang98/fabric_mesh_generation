import argparse
import os
from typing import Optional, Tuple

import numpy as np
from stl import mesh


def _find_default_final_stl(project_root: str, fabric: Optional[str]) -> str:
    """Resolve a default STL to convert.

    Priority for given fabric:
      1) data/<fabric>/final/remesh_<fabric>.stl
      2) newest *.stl in data/<fabric>/final
      3) data/<fabric>/intermediate/flat_<fabric>.stl
      4) newest *.stl in data/<fabric>/intermediate
    Fallbacks without fabric:
      5) newest *.stl in data/final
      6) newest *.stl in data/intermediate
    """
    import glob

    def newest(glob_pattern: str) -> Optional[str]:
        files = glob.glob(glob_pattern)
        if not files:
            return None
        return max(files, key=os.path.getmtime)

    if fabric:
        p1 = os.path.join(project_root, "data", fabric, "final", f"remesh_{fabric}.stl")
        if os.path.isfile(p1):
            return p1
        p2 = newest(os.path.join(project_root, "data", fabric, "final", "*.stl"))
        if p2:
            return p2
        p3 = os.path.join(project_root, "data", fabric, "intermediate", f"flat_{fabric}.stl")
        if os.path.isfile(p3):
            return p3
        p4 = newest(os.path.join(project_root, "data", fabric, "intermediate", "*.stl"))
        if p4:
            return p4

    p5 = newest(os.path.join(project_root, "data", "final", "*.stl"))
    if p5:
        return p5

    p6 = newest(os.path.join(project_root, "data", "intermediate", "*.stl"))
    if p6:
        return p6

    raise FileNotFoundError("No STL found to convert. Provide --input or populate data folders.")


def stl_to_obj(
    stl_path: str,
    obj_path: str,
    vertex_decimals: int = 6,
    from_units: str = "mm",
    to_units: str = "m",
) -> str:
    """Convert triangles from STL to OBJ with unit conversion.

    - Converts coordinates from `from_units` to `to_units` (default mm -> m).
    - Deduplicates vertices using rounding (vertex_decimals) after unit conversion.
    - Writes 'v' and 'f' records (triangle faces).
    Returns written obj_path.
    """
    if not os.path.isfile(stl_path):
        raise FileNotFoundError(f"STL not found: {stl_path}")

    m = mesh.Mesh.from_file(stl_path)
    tris = m.vectors  # (N,3,3)
    verts = tris.reshape(-1, 3)  # (N*3, 3)

    # Unit conversion (to meters by default)
    unit_scale_to_m = {"mm": 1e-3, "cm": 1e-2, "m": 1.0}
    if from_units not in unit_scale_to_m or to_units not in unit_scale_to_m:
        raise ValueError("Units must be one of: mm, cm, m")
    scale = unit_scale_to_m[from_units] / unit_scale_to_m[to_units]
    verts = verts * scale

    # Deduplicate with rounding to handle precision noise
    verts_round = np.round(verts, decimals=vertex_decimals)
    uniq, inv = np.unique(verts_round, axis=0, return_inverse=True)
    # OBJ indices start at 1
    faces = inv.reshape(-1, 3) + 1

    os.makedirs(os.path.dirname(obj_path), exist_ok=True)
    with open(obj_path, "w", encoding="utf-8") as f:
        f.write("# Converted from STL\n")
        f.write(f"o {os.path.splitext(os.path.basename(obj_path))[0]}\n")
        # Write vertices
        for v in uniq:
            f.write(f"v {v[0]:.10f} {v[1]:.10f} {v[2]:.10f}\n")
        # Write faces
        for a, b, c in faces:
            f.write(f"f {a} {b} {c}\n")
    return obj_path


def main():
    parser = argparse.ArgumentParser(
        description="Step 4: Convert a final (or intermediate) STL to an OBJ file.",
    )
    parser.add_argument("-f", "--fabric", help="Fabric name to resolve default input and output paths")
    parser.add_argument("-i", "--input", help="Explicit STL path to convert; overrides fabric-based default")
    parser.add_argument(
        "-o",
        "--output",
        help="Output OBJ path. Default: data/<fabric>/final/obj_<fabric>.obj if fabric provided, else alongside input",
    )
    parser.add_argument("--vertex-decimals", type=int, default=6, help="Rounding precision for vertex deduplication")
    parser.add_argument("--from-units", choices=["mm", "cm", "m"], default="mm", help="Input STL units (default: mm)")
    parser.add_argument("--to-units", choices=["mm", "cm", "m"], default="m", help="Output OBJ units (default: m)")

    args = parser.parse_args()

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))

    stl_path = args.input if args.input else _find_default_final_stl(project_root, args.fabric)

    # Default output path
    obj_path = args.output
    if not obj_path:
        if args.fabric:
            obj_path = os.path.join(project_root, "data", args.fabric, "final", f"obj_{args.fabric}.obj")
        else:
            base, _ = os.path.splitext(stl_path)
            obj_path = f"{base}.obj"

    written = stl_to_obj(
        stl_path,
        obj_path,
        vertex_decimals=args.vertex_decimals,
        from_units=args.from_units,
        to_units=args.to_units,
    )
    print(f"OBJ written: {written}")


if __name__ == "__main__":
    main()
