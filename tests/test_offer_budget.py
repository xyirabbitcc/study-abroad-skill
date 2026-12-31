"""Reproduce the bilingual offer lab and exercise its public CLI with fictional events."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "study-abroad"
SCRIPT = SKILL / "scripts" / "offer_budget.py"
SAMPLE = SKILL / "assets" / "offer-events.csv"
HEADER = "offer,currency,id,date,direction,amount,status\n"
PAYMENT = "A,USD,deposit,2028-05-05,out,500,confirmed"


class OfferBudget(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "events.csv"

    def cli(self, *args, expected=0, path=None):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(path or self.path), *args],
            cwd=self.path.parent, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if expected == 2:
            self.assertFalse(result.stdout, "An invalid CSV must not produce a partial report")
            self.assertTrue(result.stderr)
            return result.stderr
        self.assertFalse(result.stderr)
        return result.stdout

    def write(self, *rows):
        self.path.write_text(HEADER + "\n".join(rows) + "\n", encoding="utf-8-sig")

    def test_published_example_in_both_languages(self):
        before = SAMPLE.read_bytes()
        for lang, base, conditional, cost, peak, gap, estimate in [
            ("zh", "基准", "条件款全到账", "净支出", "最高垫资", "资金缺口", "估算"),
            ("en", "Base", "All conditional income", "Net cost", "Peak cash", "Shortfall", "Estimated"),
        ]:
            with self.subTest(lang=lang):
                text = self.cli("--cash", "USD=3500", "--lang", lang, path=SAMPLE)
                a, b = text.split("A [USD]")[1].split("B [USD]")
                for section in (a, b):
                    self.assertIn(f"{estimate} — rent", section)
                self.assertIn("award", a)
                self.assertIn(f"{base} | {cost} 2700.00 | {peak} 5900.00 | 2028-08-15 | {gap} 2400.00", a)
                self.assertIn(f"{conditional} | {cost} 700.00 | {peak} 5900.00 | 2028-08-15 | {gap} 2400.00", a)
                self.assertIn(f"{base} | {cost} 3200.00 | {peak} 3200.00 | 2028-08-15 | {gap} 0.00", b)
                self.assertNotIn(conditional, b)
        self.assertEqual(before, SAMPLE.read_bytes())

    def test_stipend_one_week_late_changes_peak_but_not_net_cost(self):
        self.path.write_text(SAMPLE.read_text(encoding="utf-8-sig").replace(
            "B,USD,stipend,2028-08-10", "B,USD,stipend,2028-08-17"), encoding="utf-8")
        b = self.cli("--cash", "USD=3500").split("B [USD]")[1]
        self.assertIn("净支出 3200.00 | 最高垫资 4400.00 | 2028-08-15 | 资金缺口 900.00", b)

    def test_approved_instalments_replace_original_balance(self):
        self.path.write_text(SAMPLE.read_text(encoding="utf-8-sig").replace(
            "A,USD,tuition_after_credit,2028-08-15,out,4500,confirmed",
            "A,USD,first,2028-08-15,out,2100,confirmed\nA,USD,second,2028-09-05,out,2400,confirmed"),
            encoding="utf-8")
        a = self.cli("--lang", "en", "--cash", "USD=3500").split("B [USD]")[0]
        self.assertIn("Base | Net cost 2700.00", a)
        self.assertIn("All conditional income | Net cost 700.00", a)
        self.assertEqual(a.count("Peak cash 3500.00 | 2028-08-15 | Shortfall 0.00"), 2)

    def test_same_day_payments_first_and_exact_decimal_arithmetic(self):
        self.write("课程甲,USD,补贴,2028-02-29,in,0.3000,confirmed",
                   "课程甲,USD,住宿,2028-02-29,out,0.1,estimate",
                   "课程甲,USD,学费,2028-02-29,out,0.2001,confirmed")
        before = self.path.read_bytes()
        report = self.cli("--lang=en", "--cash", "USD=0.3")
        self.assertIn("课程甲 [USD]", report)
        self.assertIn("Net cost 0.0001 | Peak cash 0.3001 | 2028-02-29 | Shortfall 0.0001", report)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_cash_is_optional_and_separate_by_currency(self):
        self.write(PAYMENT, "B,EUR,deposit,2028-05-05,out,200,confirmed")
        self.assertNotIn("Shortfall", self.cli("--lang=en"))
        partial = self.cli("--lang=en", "--cash", "EUR=75")
        self.assertEqual(partial.count("Shortfall"), 1)
        self.assertIn("Shortfall 125.00", partial.split("B [EUR]")[1])
        a, b = self.cli("--lang=en", "--cash", "USD=1000", "--cash", "EUR=75").split("B [EUR]")
        self.assertIn("Shortfall 0.00", a)
        self.assertIn("Shortfall 125.00", b)

    def test_early_income_can_cover_later_payments(self):
        self.write(PAYMENT, "A,USD,grant,2028-04-01,in,600,confirmed")
        self.assertIn("Net cost -100.00 | Peak cash 0.00 | —", self.cli("--lang=en"))

    def test_unknown_withholds_only_affected_offer(self):
        self.write(PAYMENT, "A,USD,housing,,out,900,unknown", "A,USD,fees,2028-08-01,out,,unknown",
                   "A,USD,aid,,in,,unknown", "B,USD,deposit,2028-05-05,out,400,confirmed")
        for lang, label, base in [("zh", "缺资料，暂停计算", "基准"), ("en", "calculation withheld", "Base")]:
            with self.subTest(lang=lang):
                a, b = self.cli("--lang", lang, expected=1).split("A [USD]")[1].split("B [USD]")
                self.assertIn(label, a)
                self.assertIn("housing, fees, aid", a)
                self.assertNotIn(base, a)
                self.assertIn(base, b)
                self.assertIn("400.00", b)

    def test_invalid_event_in_later_row_stops_report(self):
        for bad_row in [
            PAYMENT, "A,EUR,rent,2028-08-01,out,100,estimate",
            "A,USD,rent,2028-08-01,out,100,conditional", "A,USD,rent,2028-08-01,out,100,maybe",
            "A,USD,rent,2028-08-01,pay,100,confirmed", "A,USD,rent,2028-02-30,out,100,confirmed",
            "A,USD,rent,,out,100,estimate", "A,USD,rent,2028-08-01,out,,confirmed",
            "A,USD,,2028-08-01,out,100,estimate", "A,USD,rent,2028-08-01,out,100",
        ]:
            with self.subTest(row=bad_row):
                self.write(PAYMENT, bad_row)
                self.assertIn("Line 3", self.cli("--lang=en", expected=2))
        self.write(PAYMENT, PAYMENT)
        self.assertIn("第 3 行", self.cli(expected=2))

    def test_bad_amounts_and_cash_arguments(self):
        for amount in ("-5", "1.00001", "1234567890123", "1e5", "NaN", '"1,000"'):
            with self.subTest(amount=amount):
                self.write(PAYMENT.replace(",500,", f",{amount},"))
                self.cli(expected=2)
        self.write(PAYMENT)
        for args in [("--cash", "USD=-1"), ("--cash", "EUR=200"),
                     ("--cash", "USD=1", "--cash", "USD=2"), ("--cash", "USD")]:
            with self.subTest(args=args):
                self.cli(*args, expected=2)

    def test_unreadable_empty_malformed_and_oversized_files(self):
        self.cli(expected=2)  # Missing file
        for data in (b"", HEADER.encode(), b"wrong,header\n", b"\xff", HEADER.encode() + b'"unterminated'):
            with self.subTest(data=data):
                self.path.write_bytes(data)
                self.cli(expected=2)
        self.path.write_bytes(b"x" * 2_000_001)
        self.assertIn("2 MB", self.cli(expected=2))

    def test_linked_input_is_refused(self):
        try:
            self.path.symlink_to(SAMPLE)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Test symlinks unavailable on this system: {exc}")
        self.assertIn("symbolic link", self.cli("--lang=en", expected=2))


if __name__ == "__main__":
    unittest.main()
