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
