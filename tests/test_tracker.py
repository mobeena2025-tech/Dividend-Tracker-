import unittest

from tracker import amount, follows, parse, report


def feed(company, purpose, series="EQ"):
    return (f"<item><title>{company} - Ex-Date: 11-Dec-2026</title>"
            f"<description>SERIES:{series} |PURPOSE:{purpose} |FACE VALUE:2 "
            "|RECORD DATE:11-Dec-2026</description></item>")


def rss(*items):
    return f"<rss><channel>{''.join(items)}</channel></rss>"


class Tests(unittest.TestCase):
    def test_reads_a_dividend(self):
        [row] = parse(rss(feed("Patanjali Foods Limited",
                               "INTERIM DIVIDEND - RS 1.25 PER SHARE")))
        self.assertEqual((row["company"], row["amount"], row["record_date"]),
                         ("Patanjali Foods Limited", 1.25, "2026-12-11"))

    def test_skips_splits_and_bond_interest(self):
        self.assertEqual(parse(rss(feed("A Limited", "FACE VALUE SPLIT"),
                                   feed("B Limited", "INTEREST PAYMENT"))), [])

    def test_keeps_trust_interest(self):
        self.assertEqual(len(parse(rss(feed("X InvIT", "INTEREST PAYMENT")))), 1)

    def test_adds_regular_and_special(self):
        self.assertEqual(
            amount("DIVIDEND - RS 8 PER SHARE/SPECIAL DIVIDEND - RE 0.50"), 8.5)

    def test_watchlist_and_upcoming(self):
        self.assertTrue(follows("Infosys Limited", ["infosys"]))
        row = {"company": "A", "purpose": "DIVIDEND", "amount": 1,
               "ex_date": "2026-01-02", "record_date": "2026-01-02"}
        self.assertIn("None.", report([], [row], "2026-02-01"))


if __name__ == "__main__":
    unittest.main()
