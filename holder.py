"""Print two identical brackets. Z points toward the closet wall. Units are mm."""
import argparse
from pathlib import Path
from build123d import (
    Align, Box, Cone, Cylinder, Pos, Rot, export_step, export_stl,
)
import trimesh

OUT = Path(__file__).resolve().parent
PITCH = 225
PEG = 4.8
INSERT = 9
ROLL = 60
R = ROLL / 2 + 1
WALL = 4
DEPTH = 40
WIDTH = PITCH + 16
BASE = (Align.CENTER, Align.CENTER, Align.MIN)


def peg(diameter):
    radius = diameter / 2
    return Cylinder(radius, INSERT - 1, align=BASE) + Pos(Z=INSERT - 1) * Cone(
        radius, radius - 0.5, 1, align=BASE
    )


def bracket():
    # Front ring, two intermediate rings and a solid wall-side strip.
    # The strip ties adjacent troughs together and carries both pegs.
    outer = R + WALL
    part = Pos(0, -outer/2, DEPTH-5) * Box(WIDTH, outer, 5, align=BASE)
    for x in (-74, 0, 74):
        shell = Cylinder(outer, DEPTH, align=BASE) & (
            Pos(0, -outer/2, 0) * Box(2*outer+2, outer, DEPTH, align=BASE)
        )
        # Tangential slots leave continuous rails along the roll axis.
        windows = [
            Rot(Z=angle) * Pos(0, -R-WALL/2, z) * Box(6.5, WALL+4, 8)
            for angle in range(-72, 73, 18)
            for z in (8, 19, 30)
        ]
        shell = shell.cut(*windows)
        part += Pos(X=x) * shell
        part -= Pos(x, 0, -1) * Cylinder(R, DEPTH+2, align=BASE)
    for x in (-PITCH/2, PITCH/2):
        part += Pos(x, -14, DEPTH) * peg(PEG)
    return part.clean()


def save(name, shape):
    assert shape.is_valid and len(shape.solids()) == 1
    export_step(shape, OUT / f"{name}.step")
    path = OUT / f"{name}.stl"
    export_stl(shape, path, tolerance=0.035, angular_tolerance=0.1)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and mesh.body_count == 1
    assert max(mesh.extents[:2]) < 256
    print(name, mesh.extents, "mm", round(mesh.volume / 1000, 1), "cm³")


def main():
    parser = argparse.ArgumentParser(description="Generate the wrapping paper holder and peg gauge.")
    parser.add_argument(
        "--view", action="store_true",
        help="Preview both parts in OCP CAD Viewer without writing STEP or STL files.",
    )
    args = parser.parse_args()
    gauge = Cylinder(9, 3, align=BASE) + Pos(Z=3) * peg(PEG)
    holder = bracket()
    if args.view:
        from ocp_vscode import show

        show(holder, Pos(Y=20) * gauge, names=["Holder", "Peg test"])
    else:
        save("peg_test", gauge)
        save("holder", holder)


if __name__ == "__main__":
    main()
