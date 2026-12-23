import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from reconcile import MAX_BYTES, MAX_ROWS, differences, parse_snapshot

ROOT = Path(__file__).resolve().parent


class ReconcileTests(unittest.TestCase):
    def test_bom_and_crlf(self):
        self.assertEqual(parse_snapshot(b"\xef\xbb\xbfsku,quantity\r\nX-1,0\r\n", "sample"), {"X-1": 0})

    def test_duplicate_even_when_the_qty_is_equal(self):
        with self.assertRaisesRegex(ValueError, "sample line 3: duplicate SKU A"):
            parse_snapshot(b"sku,quantity\nA,1\nA,1\n", "sample")

    def test_invalid_rows_and_encoding(self):
        for bad in (b"qty,sku\n", b"sku,quantity\nA,-1\n", b"sku,quantity\nA,01\n",
                    b"sku,quantity\nA,1,extra\n", b"sku,quantity\nA,\xff\n", b'sku,quantity\n"A,1\n'):
            with self.subTest(raw=bad), self.assertRaises(ValueError):
                parse_snapshot(bad, "sample")

    def test_limits(self):
        with self.assertRaisesRegex(ValueError, "byte limit"):
            parse_snapshot(b"x" * (MAX_BYTES + 1), "sample")
        rows = "".join(f"A{i},1\n" for i in range(MAX_ROWS + 1))
        with self.assertRaisesRegex(ValueError, "row limit"):
            parse_snapshot(("sku,quantity\n" + rows).encode(), "sample")

    def test_difference_order_signed_delta_and_missing_vs_zero(self):
        report = differences({"C": 4, "A": 0, "D": 3}, {"B": 5, "C": 2, "D": 3})
        self.assertEqual([x["sku"] for x in report], ["A", "B", "C"])
        self.assertEqual([x["status"] for x in report], ["missing", "unexpected", "quantity_mismatch"])
        self.assertEqual([x["delta"] for x in report], [None, None, -2])
        self.assertEqual(report[0]["expected"], 0)
        self.assertIsNone(report[0]["counted"])

    def test_cli_difference_and_same(self):
        def run(*paths):
            return subprocess.run([sys.executable, str(ROOT / "reconcile.py"), *paths],
                                  cwd=ROOT, capture_output=True, text=True)
        result = run("expected.csv", "counted.csv")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["difference_count"], 3)
        result = run("expected.csv", "expected.csv")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["differences"], [])

    def test_cli_rejects_invalid_input_without_partial_stdout(self):
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "bad.csv"
            bad.write_text("sku,quantity\nA,2\nB,?\n", encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "reconcile.py"), "expected.csv", str(bad)],
                                    cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("counted line 3", result.stderr)


if __name__ == "__main__":
    unittest.main()
