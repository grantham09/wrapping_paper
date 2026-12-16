import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from optimize_pins import optimize, read


def example():
    lines = ["G90", "M83", "; Z_HEIGHT: 40", "G1 X13.5 Y110 Z40 F1800", "M106 S255"]
    for layer in range(1, 46):
        z = 40 + layer / 5
        lines.extend(
            ["; CHANGE_LAYER", f"; Z_HEIGHT: {z}", f"M73 P{layer}", f"G1 Z{z} F600"]
        )
        for x in [15.5, 240.5] if layer % 2 else [240.5, 15.5]:
            lines.extend(
                [
                    "G1 E-0.8 F1800",
                    f"G1 X{x - 2} Y110 F9000",
                    "G1 E0.8 F1800",
                    f"G1 X{x + 2} E0.1 F1800",
                    "G1 Y112 E0.05",
                    f"G1 X{x - 2} E0.1",
                    "G1 Y110 E0.05",
                ]
            )
    return "\n".join(lines + ["; filament end gcode", "M104 S0", ""])


class PinTests(unittest.TestCase):
    def test_sequence(self):
        s, n, c = optimize(example())
        self.assertEqual((n, c), (45, 1))
        self.assertEqual(s.count("G1 Z51.0000"), 1)
        self.assertIn("G1 Z51.0000 F600\nG1 X238.5 Y110.0 F9000\nG1 Z40.2 F600", s)
        self.assertEqual(s.count("E0.1 F144.000"), 180)
        self.assertTrue(s.endswith("; filament end gcode\nM104 S0\n"))
        self.assertLess(s.index("pin 1, Z 49"), s.index("pin 2, Z 40.2"))
        with self.assertRaises(ValueError):
            optimize(s)

    def test_rejections(self):
        for old, new in [
            ("M83", "M82"),
            ("G90", "G91"),
            ("M73 P5", "T1"),
            ("M73 P7", "G2 X1 I1"),
            ("X242.5", "X220"),
            ("E-0.8", "E-0.7"),
            ("; filament end gcode", "; unknown"),
        ]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                optimize(example().replace(old, new))

    def test_archive(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "plate.gcode.3mf"
            with ZipFile(path, "w") as z:
                z.writestr("Metadata/plate_1.gcode", example())
            self.assertEqual(read(path), example())
            with ZipFile(path, "a") as z:
                z.writestr("Metadata/plate_2.gcode", example())
            with self.assertRaises(ValueError):
                read(path)
