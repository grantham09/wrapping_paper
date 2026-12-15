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
