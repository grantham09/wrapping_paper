"""Print two identical brackets. Z points toward the closet wall. Units are mm."""
import argparse
from pathlib import Path
from build123d import (
    Align, Box, Cone, Cylinder, Plane, Polygon, Pos, Rot, extrude, export_step, export_stl,
)
import trimesh

OUT = Path(__file__).resolve().parent
PITCH = 225
PEG = 4.8
GRIP_DIAMETER = 5.15  # Across opposite rib crests in a nominal 5 mm hole
INSERT = 9
ROLL = 60
R = ROLL / 2 + 1
WALL = 2.4
DEPTH = 40
WIDTH = PITCH + 16
BASE = (Align.CENTER, Align.CENTER, Align.MIN)


def peg(diameter):
    radius = diameter / 2
    core = Cylinder(radius, INSERT - 1, align=BASE) + Pos(Z=INSERT - 1) * Cone(
        radius, radius - 0.5, 1, align=BASE
    )
    # Round crush ribs localize interference while keeping the load-bearing
    # core intact. Fade both ends into the shaft for insertion and removal.
    rib_radius = 0.5
    offset = GRIP_DIAMETER / 2 - rib_radius
    end_radius = 0.15
    assert offset + end_radius < radius < offset + rib_radius
    rib = Pos(Z=0.5) * Cone(end_radius, rib_radius, 1, align=BASE)
    rib += Pos(Z=1.5) * Cylinder(rib_radius, INSERT - 3.5, align=BASE)
    rib += Pos(Z=INSERT - 2) * Cone(rib_radius, end_radius, 1, align=BASE)
    return core.fuse(*(Rot(Z=a) * Pos(X=offset) * rib for a in range(0, 360, 90)))


def bracket():
    # A shallow rail ties the rims together. Keep full-height pads at the pegs.
    outer = R + WALL
    rail = 6
    part = Pos(Y=-rail/2) * Box(WIDTH, rail, DEPTH, align=BASE)
    for side in (-1, 1):
        part += Pos(side*(WIDTH/2 - 9), -9.5, 0) * Box(18, 19, DEPTH, align=BASE)

    # Long slots leave continuous ribs and 4 mm bands at both ends.
    # The roof rises 5.5 mm over 4.8 mm to print without support.
    profile = Plane.XZ * Polygon(
        (-4.8, 4), (4.8, 4), (4.8, DEPTH-9.5), (0, DEPTH-4), (-4.8, DEPTH-9.5),
        align=None,
    )
    cutter = extrude(profile, amount=WALL + 4)
    windows = [
        Rot(Z=angle) * Pos(Y=-R+2) * cutter
        for angle in range(-48, 49, 24)
    ]
    for x in (-74, 0, 74):
        shell = Cylinder(outer, DEPTH, align=BASE) & (
            Pos(0, -outer/2, 0) * Box(2*outer+2, outer, DEPTH, align=BASE)
        )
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
    # Reject undersides steeper than 45 degrees from vertical above the bed.
    above_bed = mesh.triangles_center[:, 2] > 0.001
    assert (mesh.face_normals[above_bed, 2] >= -0.708).all()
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
