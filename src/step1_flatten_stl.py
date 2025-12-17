import argparse
import os
import sys
from typing import Optional

import numpy as np
from stl import mesh

# Local imports
from flatten_stl import flatten_stl_z_to_zero, _prepare_fabric_source


def verify_flattened(out_path: str) -> None:
    m = mesh.Mesh.from_file(out_path)
    z = m.vectors[:, :, 2]
    if not np.allclose(z, 0.0):
        raise AssertionError("Verification failed: Non-zero z values found after flattening.")


def run_step1(fabric: str, input_path: Optional[str] = None, output_path: Optional[str] = None) -> str:
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))

    # If no input provided, auto-pick newest STL and rename to <fabric>.stl
    if input_path is None:
        input_path = _prepare_fabric_source(fabric, project_root)

    out = flatten_stl_z_to_zero(input_path, output_path, fabric)

    # Automatic verification
    verify_flattened(out)
    return out


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Step 1: Prepare input and flatten STL (Z=0). "
            "If no input is provided, the script picks the newest STL in data/<fabric>/source, "
            "renames it to <fabric>.stl, flattens it, and verifies output."
        )
    )
    parser.add_argument("-f", "--fabric", required=True, help="Fabric name; organizes data under data/<fabric>/...")
    parser.add_argument("-i", "--input", help="Optional input STL path; if omitted, auto-pick from data/<fabric>/source")
    parser.add_argument("-o", "--output", help="Optional output STL path; default is data/<fabric>/intermediate/flat_<fabric>.stl")

    args = parser.parse_args()

    try:
        out = run_step1(args.fabric, args.input, args.output)
        print(f"Step 1 complete. Flattened and verified: {out}")
        sys.exit(0)
    except Exception as e:
        print(f"Error during Step 1: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
