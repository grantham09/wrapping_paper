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
with a 0.4 mm nozzle. Print `peg_test.stl` first to check the 4.8 mm peg fit.
