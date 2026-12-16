"""Reorder the final two isolated pins of a single upright holder."""

import argparse
from dataclasses import dataclass
from itertools import groupby
import math
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

HEIGHT = re.compile(r"(?im)^;\s*(?:Z_HEIGHT|Z)\s*:\s*([\d.]+)\s*$")
END = re.compile(
    r"(?i)^;\s*(?:filament end gcode|machine_end_gcode_start|end gcode|custom gcode: end_filament_gcode|EXECUTABLE_BLOCK_END)"
)
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    if path.suffix.lower() == ".3mf":
        with ZipFile(path) as archive:
            files = [n for n in archive.namelist() if n.lower().endswith(".gcode")]
            require(len(files) == 1, "Export exactly one sliced plate")
            return archive.read(files[0]).decode()
    return path.read_bytes().decode()


@dataclass
class Move:
    index: int
    start: tuple
    end: tuple
    feed: float
    e: float
    code: str
    settings: tuple

    @property
    def printing(self):
        return self.e > 0 and self.start[:2] != self.end[:2]


def setting_key(op, args):
    if op == "M204":
        return "accel"
    return next((a for a in args if a.startswith("P")), "P0")


def parse(lines, begin, stop):
    # Resolve inherited coordinates and feed from the untouched body.
    pos = {}
    modes = {}
    settings = {}
    for line in lines[:begin]:
        words = line.partition(";")[0].upper().split()
        if not words:
            continue
        op = words[0]
        if op in ("M106", "M107", "M204") and all(
            re.fullmatch("[PSTR]" + NUMBER, a) for a in words[1:]
        ):
            settings[setting_key(op, words[1:])] = " ".join(words)
        if op == "G91":
            pos.clear()
        for key, options in [
            ("xyz", ("G90", "G91")),
            ("e", ("M82", "M83")),
            ("units", ("G20", "G21")),
        ]:
            if op in options:
                modes[key] = op
        if op in ("G0", "G1", "G2", "G3", "G92"):
            for w in words[1:]:
                if re.fullmatch("[XYZF]" + NUMBER, w):
                    pos[w[0]] = float(w[1:])
    require(
        modes.get("xyz") == "G90"
        and modes.get("e") == "M83"
        and modes.get("units", "G21") == "G21",
        "Need G90, M83 and millimeters",
    )
    require(all(k in pos for k in "XYZF"), "Missing initial motion state")
    moves = []
    for i in range(begin, stop):
        code = lines[i].partition(";")[0].strip().upper()
        if not code:
            continue
        op, *args = code.split()
        error = f"Unsupported line {i + 1}: {code}"
        if op in ("M73", "M991") or code in ("M400", "G92 E0", "M83", "G90"):
            continue
        if op in ("M106", "M107", "M204"):
            require(all(re.fullmatch("[PSTR]" + NUMBER, a) for a in args), error)
            key = setting_key(op, args)
            if key not in settings:
                require(
                    not any(m.printing for m in moves),
                    "Setting first appears mid-print: " + code,
                )
            settings[key] = code
            continue
        require(
            op in ("G0", "G1")
            and all(re.fullmatch("[XYZEF]" + NUMBER, w) for w in args),
            error,
        )
        values = {w[0]: float(w[1:]) for w in args}
        require(len(values) == len(args), error)
        start = tuple(pos[k] for k in "XYZ")
        pos.update(values)
        end = tuple(pos[k] for k in "XYZ")
        require(pos["F"] > 0, error)
        moves.append(
            Move(
                i,
                start,
                end,
                pos["F"],
                values.get("E", 0),
                " ".join([op] + [w for w in args if w[0] != "F"]),
                tuple(settings.values()),
            )
        )
    return moves


def optimize(text, seconds=5):
    require(
        math.isfinite(seconds) and seconds >= 2,
        "Minimum layer time must be at least 2 s",
    )
    require("; Sequential pin" not in text, "Already processed")
    lines = text.splitlines(keepends=True)
    markers = [(i, float(m[1])) for i, l in enumerate(lines) if (m := HEIGHT.match(l))]
    peaks = [(i, z) for i, z in markers if z > 40.001]
    require(
        peaks and abs(peaks[-1][1] - 49) < 0.05,
        "Expected Z_HEIGHT markers through 49 mm",
    )
    begin = peaks[0][0]
    require(
        any(i < begin and abs(z - 40) < 0.01 for i, z in markers),
        "Need a layer at exactly 40 mm",
    )
    stop = next(
        (i for i in range(peaks[-1][0], len(lines)) if END.match(lines[i])), None
    )
    require(stop is not None, "Missing end G-code marker")
    moves = parse(lines, begin, stop)
    prints = [m for m in moves if m.printing]
    require(prints, "No pin extrusion")
    first, last = prints[0], prints[-1]
    require(
        all(math.isfinite(v) for m in moves for v in (*m.end, m.feed, m.e)),
        "Nonfinite movement",
    )
    require(
        all(m.e <= 0 or m.printing or m.start == m.end for m in moves),
        "Unexpected prime while moving",
    )
    xs = [m.end[0] for m in prints]
    ys = [m.end[1] for m in prints]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    require(116 <= cx <= 140 and 4 <= cy <= 252, "Center a single holder along X")

    def side(m):
        return int(m.end[0] > cx)

    for m in prints:
        center = (cx + (side(m) - 0.5) * 225, cy)
        require(
            m.start[2] == m.end[2]
            and all(math.dist(p[:2], center) < 2.85 for p in (m.start, m.end)),
            f"Unexpected extrusion at line {m.index + 1}",
        )
    groups = [
        (key, list(group))
        for key, group in groupby(prints, lambda m: (m.end[2], side(m)))
    ]
    require(
        len(groups) == 2 * len(peaks),
        "Expected one contiguous path group per pin per layer",
    )
    blocks = [[], []]
    prev = 40
    for n, (index, z) in enumerate(peaks):
        require(0.05 <= z - prev <= 0.321, "Unexpected layer step")
        prev = z
        pair = groups[2 * n : 2 * n + 2]
        require(
            {key for key, _ in pair} == {(z, 0), (z, 1)},
            "Missing pin or incorrect layer height",
        )
        limit = peaks[n + 1][0] if n + 1 < len(peaks) else stop
        for (_, s), group in pair:
            a, b = group[0].index, group[-1].index
            require(index < a <= b < limit, "Layer marker mismatch")
            blocks[s].append((a, b))
    # Keep the original final pin and its exact exit position for the footer.
    order = blocks[1 - side(last)] + blocks[side(last)]
    ordered = sorted(order)
    for (_, b), (a, _) in zip(ordered, ordered[1:]):
        gap = [m for m in moves if b < m.index < a]
        require(abs(sum(m.e for m in gap)) < 0.001, "Unbalanced inter-pin retraction")
    retr = [m for m in moves if m.e < 0 and m.start == m.end]
    require(
        retr and 0.1 <= -retr[0].e <= 2,
        "Need a normal standalone retraction, disable wipe",
    )
    distance, speed = -retr[0].e, retr[0].feed
    out = lines[: first.index]
    current = first.start
    crossings = 0
    for a, b in order:
        block = [m for m in moves if a <= m.index <= b]
        start = block[0].start
        out.append(f"; Sequential pin {side(block[0]) + 1}, Z {start[2]}\n")
        if current != start:
            cross = abs(current[0] - start[0]) > 100
            crossings += cross
            high = max(current[2], start[2]) + (2 if cross else 0.4)
            out.extend(
                [
                    f"G1 E-{distance} F{speed}\n",
                    f"G1 Z{high:.4f} F600\n",
                    f"G1 X{start[0]} Y{start[1]} F9000\n",
                    f"G1 Z{start[2]} F600\n",
                    f"G1 E{distance} F{speed}\n",
                ]
            )
        duration = sum(
            60 * math.dist(m.start, m.end) / m.feed for m in block if m.printing
        )
        scale = min(1, duration / seconds)
        settings = None
        for m in block:
            require(
                all(
                    abs(p[0] - start[0]) < 7
                    and abs(p[1] - start[1]) < 7
                    and start[2] <= p[2] <= start[2] + 1
                    for p in (m.start, m.end)
                ),
                "Nonlocal movement within pin",
            )
            if settings != m.settings:
                out.extend(c + "\n" for c in m.settings)
                settings = m.settings
            if m.code != "G1" and m.code != "G0":
                feed = m.feed * scale if m.printing else m.feed
                require(feed >= 60, "Cooling would require less than 1 mm/s")
                out.append(f"{m.code} F{feed:.3f}\n")
        current = block[-1].end
    out.append(f"G1 F{last.feed}\n")
    out.extend(lines[last.index + 1 :])
    # Re-interpret the rewritten moves before exposing a file to the caller.
    rewritten = parse(out, begin, len(out) - (len(lines) - last.index - 1))

    def paths(items):
        return sorted((m.start, m.end, m.e, m.settings) for m in items if m.printing)

    require(paths(rewritten) == paths(prints), "Extrusion paths or settings changed")
    require(
        abs(
            sum(m.e for m in rewritten)
            - sum(m.e for m in moves if m.index <= last.index)
        )
        < 0.001,
        "Net extrusion changed",
    )
    require(
        rewritten[-1].end == last.end and rewritten[-1].feed == last.feed,
        "Footer state changed",
    )
    return "".join(out), len(peaks), crossings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--clearance-checked", action="store_true")
    parser.add_argument("--min-layer-time", type=float, default=5)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    try:
        result, count, crossings = optimize(read(args.source), args.min_layer_time)
        print(
            f"{count} layers per pin, {crossings} long transfers including entry. Check clearance at Z51 and descent to the second pin."
        )
        if not args.dry_run:
            require(
                args.clearance_checked,
                "Verify toolhead clearance first, then pass --clearance-checked",
            )
            target = args.output or args.source.with_suffix(".sequential.gcode")
            require(target.suffix.lower() == ".gcode", "Output must be plain .gcode")
            with target.open("xb") as f:
                f.write(result.encode())
            print(target)
    except (ValueError, OSError, BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
