import argparse
import os
from typing import Optional, Tuple

import numpy as np
from stl import mesh
import matplotlib
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def _find_default_stl(project_root: str, fabric: Optional[str]) -> str:
    """Resolve a sensible default STL path to visualize.

    Priority:
    1) data/<fabric>/final/remesh_<fabric>.stl (if fabric given)
    2) newest *.stl in data/<fabric>/final (if fabric given)
    3) data/<fabric>/intermediate/flat_<fabric>.stl (if fabric given)
    4) newest *.stl in data/<fabric>/intermediate (if fabric given)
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

    raise FileNotFoundError("No STL found to visualize. Provide --input or populate data folders.")


def _autoscale(ax, vertices: np.ndarray) -> None:
    # vertices shape: (Ntri, 3, 3)
    pts = vertices.reshape(-1, 3)
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    xyz_min = np.min(pts, axis=0)
    xyz_max = np.max(pts, axis=0)
    max_range = (xyz_max - xyz_min).max()
    if max_range == 0:
        max_range = 1.0
    mid = (xyz_max + xyz_min) / 2
    ax.set_xlim(mid[0] - max_range / 2, mid[0] + max_range / 2)
    ax.set_ylim(mid[1] - max_range / 2, mid[1] + max_range / 2)
    ax.set_zlim(mid[2] - max_range / 2, mid[2] + max_range / 2)


def visualize_stl(
    stl_path: str,
    save_path: Optional[str] = None,
    title: Optional[str] = None,
    show: bool = True,
    elev: float = 45.0,
    azim: float = -60.0,
    dpi: int = 150,
) -> Optional[str]:
    """Visualize an STL using matplotlib and optionally save a PNG.

    Returns the save_path if a file was written, else None.
    """
    if not os.path.isfile(stl_path):
        raise FileNotFoundError(f"STL not found: {stl_path}")

    m = mesh.Mesh.from_file(stl_path)
    verts = m.vectors  # (N, 3, 3)

    fig = plt.figure()
    ax = fig.add_subplot(111, projection="3d")

    coll = Poly3DCollection(verts, linewidths=0.2, alpha=0.85)
    coll.set_edgecolor((0.2, 0.2, 0.2, 0.3))
    coll.set_facecolor((0.6, 0.7, 0.9, 1.0))
    ax.add_collection3d(coll)

    _autoscale(ax, verts)

    if title:
        ax.set_title(title)

    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z")
    ax.view_init(elev=elev, azim=azim)

    written = None
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, dpi=dpi, bbox_inches="tight")
        written = save_path

    if show:
        plt.show()
    else:
        plt.close(fig)

    return written


def main():
    parser = argparse.ArgumentParser(
        description="Step 3: Visualize an STL (final or intermediate) and optionally save a PNG preview.",
    )
    parser.add_argument("-f", "--fabric", help="Fabric name to resolve default paths (data/<fabric>/final)")
    parser.add_argument("-i", "--input", help="Explicit STL path to visualize; overrides fabric-based default")
    parser.add_argument("-s", "--save", help="Optional PNG output path (default: data/<fabric>/final/preview_<fabric>.png if fabric provided)")
    parser.add_argument("--no-show", action="store_true", help="Do not open an interactive window (save only)")

    args = parser.parse_args()

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))

    stl_path = args.input if args.input else _find_default_stl(project_root, args.fabric)

    # Default save if requested without a path and fabric is known
    save_path = args.save
    if save_path is None and args.fabric:
        save_path = os.path.join(project_root, "data", args.fabric, "final", f"preview_{args.fabric}.png")

    title = os.path.basename(stl_path)
    out = visualize_stl(stl_path, save_path=save_path, title=title, show=not args.no_show)

    if out:
        print(f"Preview saved: {out}")
    print(f"Visualized: {stl_path}")


if __name__ == "__main__":
    main()
