# wrapping_paper

Use [uv](https://docs.astral.sh/uv/) from the project directory. Run
`uv sync --locked` to install the locked Python dependencies.

- Run `uv run holder.py` to generate and validate STEP and STL files for the holder and peg test. This replaces previous exports.
- Run `uv run holder.py --view` to preview both parts side by side without changing the exports.

For preview, start OCP CAD Viewer in VS Code first. Alternatively, run
`uv run python -m ocp_vscode --host 127.0.0.1 --port 3939` in a separate
terminal, open the local viewer in a browser on port 3939, then run the preview command.

Keep build123d at 0.12.0 for now. The locked OCP viewer uses Open Cascade 7 APIs
that are missing from the Open Cascade 8 bindings used by build123d 0.13 and 0.14.

## Printing without supports

Print two copies of `holder.stl` in the exported orientation, with the three
curved rims flat on the bed and the pegs pointing straight up. In Bambu Studio,
disable supports and check the sliced preview. The connecting webs start on
the bed and the pointed windows close gradually. Try a 0.20 mm layer height
with a 0.4 mm nozzle.

## Checking the friction fit

Print `peg_test.stl` first using the same filament and settings as the holder.
The 9 mm peg has a 4.8 mm solid core and four tapered crush ribs measuring
5.15 mm across opposite crests. In a 5 mm hole each rib has 0.075 mm of
nominal interference. Actual grip depends on the print and the shelf material.

Check that the hole is at least 9 mm deep. Press the gauge straight in by hand.
Aim for a snug fit that seats flush and resists a gentle pull. Stop if it binds.
For a tighter or looser fit, increase or decrease `GRIP_DIAMETER` in
`holder.py` by 0.05 mm, run `uv run holder.py`, and print a fresh gauge.
The ribs can flatten with repeated insertion. Check retention before loading.

## Lightweight bracket

The 2.4 mm trough walls have five long slots per cradle. A 6 mm rail joins
the rims, with 19 mm tall pads at the pegs. The roll openings remain 62 mm
across and the bracket still reaches 40 mm into the closet.

Compared with commit `158b8bf`, CuraEngine estimated 33% less extruded
material and 28% less time per bracket. The comparison used the same
Ender 3 profile with a 256 mm bed override, 0.4 mm nozzle, 0.20 mm layers,
two walls, 3 mm infill line spacing, no supports and no adhesion structures.
Slice with your own Bambu profile for machine-specific estimates. Check the
thinner ribs for flex under a gradually applied load before filling all slots.

## Experimental sequential pin printing

Slice **one** centered holder, long dimension along X, pegs up, single filament,
0.20 mm layers including the first. Use absolute XYZ, relative extrusion,
linear moves and standalone retractions. Disable arc fitting, wipe, timelapse
and custom layer actions. Export plain G-code or a sliced single-plate
`.gcode.3mf`. Check the file without writing anything first.

```sh
uv run optimize_pins.py holder.gcode --dry-run
```

The script requires layer height markers at Z40 through Z49 and an identifiable
end section. Unsupported pin commands stop processing. It groups extrusion
by pin, retains the original last pin for the footer, and checks the rewritten
extrusion paths and net extrusion. It replaces inter-layer travel and skips
pin progress messages, so time and layer displays can be inaccurate.
`--min-layer-time 5` slows deposition to target at least five seconds per
pin layer. Cooling and stringing depend on the material and printer.

Check clearance for **the entire gantry and toolhead** with the first pin
at 49 mm while the nozzle travels at Z51 and descends to Z40.2 at the other
end. The script cannot verify this. Only after confirming clearance, write
a new plain G-code file and inspect the transfer in a toolpath viewer.

```sh
uv run optimize_pins.py holder.gcode --clearance-checked -o holder.sequential.gcode
```

Existing files are never overwritten. This is experimental and has not been
validated on an A1. Run `uv run python -m unittest` for the synthetic tests.
