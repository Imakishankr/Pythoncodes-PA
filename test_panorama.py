import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from panorama import main, records, render

SAMPLE = Path("examples/addresses.csv")
EXPECTED = Path("examples/expected.txt").read_text().splitlines()


class Tests(unittest.TestCase):
    def test_modes(self):
        for mode, lines in {
            "all": EXPECTED,
            "addresses": EXPECTED[:2],
            "members": EXPECTED[2:],
            "groups": ["set device-group demo address-group sites",
                       "set device-group demo address-group frontend"],
        }.items():
            with self.subTest(mode=mode), contextlib.redirect_stdout(io.StringIO()) as out:
                main([str(SAMPLE), "--device-group", "demo", "--mode", mode])
                self.assertEqual(out.getvalue().splitlines(), lines)

    def test_minimal_headers(self):
        self.assertEqual(render([["Group"], ["sites"]], "demo", "groups"),
                         "set device-group demo address-group sites\n")
        self.assertEqual(render([["Group", "Name"], ["sites", "web"]], "demo", "members"),
                         EXPECTED[2] + "\n")

    def test_duplicates(self):
        rows = list(records(SAMPLE))
        self.assertEqual(render(rows + rows[1:], "demo").splitlines(), EXPECTED)

    def test_reject(self):
        rows = list(records(SAMPLE))
        for row in [["web", "other.example.org", "sites"], ["web", "web.example.com", "web"],
                    ["invalid;name", "web.example.com", "sites"], ["a", "192.0.2.1", "sites"],
                    ["a", "x..org", "sites"], ["a", "x.org\nexit", "sites"],
                    ["a", "x.org", "g\nexit"], ["a", "x.org"], ["a", None, "sites"]]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                render(rows + [row], "demo")
        for data in [[], rows[:1], [["Name"]], [["Group", "Name", "Name", "FQDN"]]]:
            with self.assertRaises(ValueError):
                render(data, "demo")
        with self.assertRaises(ValueError):
            render(rows, "bad group")

    def test_excel(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.xlsx"
            book = Workbook()
            for row in records(SAMPLE):
                book.active.append(row)
            book.save(path)
            self.assertEqual(render(records(path), "demo").splitlines(), EXPECTED)
            book.active["B2"] = "=1+1"
            book.save(path)
            with self.assertRaises(ValueError):
                render(records(path), "demo")

    def test_output_protection(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            path = Path(tmp) / "out.txt"
            args = [str(SAMPLE), "--device-group", "demo", "--output", str(path)]
            with self.assertRaises(SystemExit):
                main(args + ["--device-group", "bad group"])
            self.assertFalse(path.exists())
            main(args)
            with self.assertRaises(SystemExit):
                main(args + ["--mode", "groups"])
            self.assertEqual(path.read_text().splitlines(), EXPECTED)
