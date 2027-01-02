"""Tests for scripts/journal_guard.py.  Run: python3 -m unittest scripts/test_journal_guard.py"""
import glob
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journal_guard as jg  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = '<a href="https://www.amazon.com/s?k=mug&amp;tag=nathan120e-20" target="_blank" rel="sponsored nofollow noopener">'


def page(body, style=".prose p{margin:0}"):
    return ("<html><head><style>\n%s\n</style></head><body><main><div class=\"prose\">\n"
            "    <p>Intro.</p>\n%s\n  </div></main></body></html>" % (style, body))


def run(body, **kw):
    out, log = jg.guard(page(body, **kw))
    again, log2 = jg.guard(out)
    assert again == out and not log2, "not idempotent: %r" % log2
    return out, log


class Prices(unittest.TestCase):
    def test_fixed_prices_next_to_link_become_bands(self):
        cases = {
            "(~$40)": "($25 to $50)", "(~$25)": "(Under $25)", "$39.99": "($25 to $50)",
            "about $30": "($25 to $50)", "(about $120)": "(Over $100)", "~$50": "($25 to $50)",
            "$50.01": "($50 to $100)", "$1,299": "(Over $100)", "$20\u2013$30": "($25 to $50)",
            "(~$40, pack of 2)": "($25 to $50, pack of 2)",
        }
        for before, after in cases.items():
            out, _ = run("    <ul>\n      <li>%s<strong>Mug</strong></a> %s. Nice.</li>\n    </ul>" % (A, before))
            self.assertIn("</a> %s. Nice." % after, out, before)

    def test_budget_wording_and_bands_stay(self):
        body = ("    %s\n    <h2>Gifts under $25</h2>\n    <ul>\n      <li>%s<strong>Mug</strong></a> (under $25)"
                " a mug under $30, up to $50, less than $20, over $100 or $100+.</li>\n"
                "      <li><strong>Pen</strong> ($25 to $50) %sCheck price on Amazon</a></li>\n"
                "      <li>%s<strong>Lamp</strong></a> ($50 to $100), (Over $100)</li>\n"
                "    </ul>" % (jg.DISCLOSURE_HTML, A, A, A))
        src = page(body)
        self.assertEqual(jg.guard(src), (src, []))

    def test_prices_away_from_amazon_links_are_not_touched(self):
        body = ('    <p>%sMug</a></p>\n    <p>Most cost about $30.</p>\n'
                '    <p><a href="/gifts/under-50">Mugs</a> about $30.</p>' % A)
        out, _ = run(body)
        self.assertIn("<p>Most cost about $30.</p>", out)
        self.assertIn('Mugs</a> about $30.', out)

    def test_attributes_are_not_rewritten(self):
        out, _ = run('    <p><a href="https://www.amazon.com/s?k=$40+mug&amp;tag=nathan120e-20" '
                     'rel="sponsored nofollow noopener">Mug</a> ~$40</p>')
        self.assertIn("k=$40+mug", out)
        self.assertIn("Mug</a> ($25 to $50)", out)


class Links(unittest.TestCase):
    def test_link_text_price_or_buy_phrase(self):
        out, _ = run("    <ul>\n      <li><strong>Mug</strong> %s$39.99</a></li>\n"
                     "      <li><strong>Pen</strong> (Under $25) %sBuy on Amazon</a></li>\n"
                     "      <li><strong>Cup</strong> %sBuy it here</a> (~$12)</li>\n"
                     "      <li>%s<strong>Get Out board game</strong></a></li>\n    </ul>" % (A, A, A, A))
        self.assertIn("<strong>Mug</strong> ($25 to $50) %sCheck price on Amazon</a>" % A, out)
        self.assertIn("(Under $25) %sCheck price on Amazon</a></li>" % A, out)
        self.assertIn("%sCheck price on Amazon</a> (Under $25)</li>" % A, out)
        self.assertIn("<strong>Get Out board game</strong></a>", out)

    def test_compliant_long_cta_is_kept(self):
        body = "    <p>%sCheck price on Amazon for AeroPress \u2192</a></p>" % A
        out, log = run(body)
        self.assertIn("Check price on Amazon for AeroPress \u2192</a>", out)

    def test_tag_and_rel(self):
        out, log = run('    <ul>\n'
                       '      <li><a href="https://www.amazon.com/dp/B000">A</a></li>\n'
                       '      <li><a href="https://amazon.com/s?k=b&amp;x=1" rel="nofollow">B</a></li>\n'
                       '      <li><a data-rel="x" href="https://www.amazon.com/s?k=c&tag=other-20">C</a></li>\n'
                       '      <li><a href="https://example.com/?k=d">D</a></li>\n    </ul>')
        self.assertIn('<a href="https://www.amazon.com/dp/B000?tag=nathan120e-20" rel="sponsored nofollow noopener">A</a>', out)
        self.assertIn('<a href="https://amazon.com/s?k=b&amp;x=1&amp;tag=nathan120e-20" rel="sponsored nofollow noopener">B</a>', out)
        self.assertIn('<a data-rel="x" href="https://www.amazon.com/s?k=c&tag=nathan120e-20" rel="sponsored nofollow noopener">C</a>', out)
        self.assertIn('<a href="https://example.com/?k=d">D</a>', out)


class Disclosure(unittest.TestCase):
    def test_inserted_before_first_amazon_block_with_css(self):
        out, log = run("    <h2>Picks</h2>\n    <ul>\n      <li>%sMug</a> (~$10)</li>\n    </ul>" % A)
        self.assertIn("<h2>Picks</h2>\n    %s\n    <ul>" % jg.DISCLOSURE_HTML, out)
        self.assertIn(jg.DISCLOSURE_CSS, out)
        self.assertEqual(out.count(jg.DISCLOSURE), 1)

    def test_paragraph_block_and_existing_css(self):
        out, _ = run("    <p>Try %sthis mug</a>.</p>" % A, style=".prose .disclosure{color:red}")
        self.assertIn("<p>Intro.</p>\n    %s\n    <p>Try" % jg.DISCLOSURE_HTML, out)
        self.assertNotIn(jg.DISCLOSURE_CSS, out)

    def test_existing_aff_line_is_enough(self):
        src = page('    <p class="aff" style="font-size:.85rem">%s</p>\n    <p>%sMug</a></p>' % (jg.DISCLOSURE, A))
        self.assertEqual(jg.guard(src), (src, []))

    def test_no_amazon_links_no_disclosure(self):
        src = page("    <p>Nothing to buy, about $30.</p>")
        self.assertEqual(jg.guard(src), (src, []))


class CurrentPosts(unittest.TestCase):
    def test_all_current_posts_are_unchanged(self):
        files = glob.glob(os.path.join(ROOT, "public", "blog-*.html"))
        self.assertTrue(files)
        for path in files:
            with open(path, encoding="utf-8", newline="") as f:
                doc = f.read()
            self.assertEqual(jg.guard(doc), (doc, []), path)

    def test_check_mode_exit_codes(self):
        cmd = [sys.executable, os.path.join(ROOT, "scripts", "journal_guard.py"), "--check"]
        self.assertEqual(subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode, 0)


if __name__ == "__main__":
    unittest.main()
