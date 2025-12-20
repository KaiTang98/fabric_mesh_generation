import argparse
import os
from typing import Optional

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


def visualize_stl_3d(
    stl_path: str,
    save_path: Optional[str] = None,
    title: Optional[str] = None,
    show: bool = True,
    elev: float = 45.0,
    azim: float = -60.0,
    dpi: int = 150,
) -> Optional[str]:
    if not os.path.isfile(stl_path):
        raise FileNotFoundError(f"STL not found: {stl_path}")

    m = mesh.Mesh.from_file(stl_path)
    verts = m.vectors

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


def visualize_stl_2d(
    stl_path: str,
    save_path: Optional[str] = None,
    title: Optional[str] = None,
    show: bool = True,
    dpi: int = 150,
    show_index: bool = True,
    start_index: int = 0,
    max_labels: int = 1000,
    index_type: str = "vertex",
    vertex_decimals: int = 6,
) -> Optional[str]:
    if not os.path.isfile(stl_path):
        raise FileNotFoundError(f"STL not found: {stl_path}")

    m = mesh.Mesh.from_file(stl_path)
    verts = m.vectors  # (N, 3, 3)
    xy = verts[:, :, :2]

    fig, ax = plt.subplots()

    # Draw triangle edges
    for tri in xy:
        poly = np.vstack([tri, tri[0]])
        ax.plot(poly[:, 0], poly[:, 1], color=(0.2, 0.2, 0.2), linewidth=0.5)

    # Autoscale to data bounds with a small margin
    pts2 = xy.reshape(-1, 2)
    xy_min = pts2.min(axis=0)
    xy_max = pts2.max(axis=0)
    pad = 0.05 * (xy_max - xy_min)
    if pad[0] == 0 and pad[1] == 0:
        pad = np.array([1.0, 1.0])
    ax.set_xlim(xy_min[0] - pad[0], xy_max[0] + pad[0])
    ax.set_ylim(xy_min[1] - pad[1], xy_max[1] + pad[1])
    ax.set_aspect('equal', 'box')

    if title:
        ax.set_title(title)
    ax.set_xlabel("X")
    ax.set_ylabel("Y")

    # Label indices
    if show_index:
        if index_type == "face":
            # Label triangle indices at centroids
            n = xy.shape[0]
            limit = min(n, max_labels)
            for i in range(limit):
                tri = xy[i]
                c = tri.mean(axis=0)
                ax.text(c[0], c[1], str(i + start_index), fontsize=6, color='red', ha='center', va='center')
        else:
            # Label unique vertex indices
            pts2 = xy.reshape(-1, 2)
            # Round coordinates to merge duplicates robustly
            pts_round = np.round(pts2, decimals=vertex_decimals)
            # Unique points and indices
            uniq, idx = np.unique(pts_round, axis=0, return_index=True)
            # Keep original order stable by sorting idx
            order = np.argsort(idx)
            uniq_pts = pts2[idx[order]]
            limit = min(len(uniq_pts), max_labels)
            for i in range(limit):
                p = uniq_pts[i]
                ax.plot(p[0], p[1], marker='o', markersize=1.5, color='red')
                ax.text(p[0], p[1], str(i + start_index), fontsize=5, color='red', ha='left', va='bottom')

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
        description="Step 3: Visualize an STL in 3D or 2D (with triangle indices) and optionally save a PNG.",
    )
    parser.add_argument("-f", "--fabric", help="Fabric name to resolve default paths (data/<fabric>/final)")
    parser.add_argument("-i", "--input", help="Explicit STL path to visualize; overrides fabric-based default")
    parser.add_argument("-s", "--save", help="Optional PNG output path (default: data/<fabric>/final/preview_<fabric>.png if fabric provided)")
    parser.add_argument("--no-show", action="store_true", help="Do not open an interactive window (save only)")
    parser.add_argument("--mode", choices=["3d", "2d"], default="3d", help="View mode: 3d surface or 2d XY with indices")
    parser.add_argument("--no-index", action="store_true", help="(2D only) Do not draw index labels")
    parser.add_argument("--start", type=int, default=0, help="(2D only) Starting index number for labels")
    parser.add_argument("--limit", type=int, default=1000, help="(2D only) Maximum number of labels to draw")
    parser.add_argument("--index-type", choices=["vertex", "face"], default="vertex", help="(2D only) Show vertex or face indices")
    parser.add_argument("--vertex-decimals", type=int, default=6, help="(2D only) Rounding precision for merging duplicate vertices")

    args = parser.parse_args()

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))

    stl_path = args.input if args.input else _find_default_stl(project_root, args.fabric)

    # Default save if requested without a path and fabric is known
    save_path = args.save
    if save_path is None and args.fabric:
        save_path = os.path.join(project_root, "data", args.fabric, "final", f"preview_{args.fabric}.png")

    title = os.path.basename(stl_path)
    if args.mode == "3d":
        out = visualize_stl_3d(stl_path, save_path=save_path, title=title, show=not args.no_show)
    else:
        out = visualize_stl_2d(
            stl_path,
            save_path=save_path,
            title=title,
            show=not args.no_show,
            show_index=not args.no_index,
            start_index=args.start,
            max_labels=args.limit,
            index_type=args.index_type,
            vertex_decimals=args.vertex_decimals,
        )

    if out:
        print(f"Preview saved: {out}")
    print(f"Visualized: {stl_path}")


if __name__ == "__main__":
    main()
