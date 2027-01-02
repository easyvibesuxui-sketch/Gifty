#!/usr/bin/env python3
"""Journal guard: keep Journal posts (public/blog-*.html) inside the Amazon Associates rules.

Runs as the Cloudflare Pages build command, so every deploy is checked, including
posts added by the daily Journal routine. It fixes files in place and is idempotent:
a second run changes nothing.

What it fixes, only in the block (list item, paragraph, table cell, ...) that holds an
amazon.com link:
  * a fixed price ("~$40", "$39.99", "about $30", "(~$40)") becomes the price band the
    catalogue build uses: (Under $25), ($25 to $50), ($50 to $100), (Over $100).
    Budget wording ("under $25", "over $100", "up to $50") is left alone.
  * link text that is a price or a "Buy on Amazon"-style phrase becomes
    "Check price on Amazon" (a price that was in the link text moves in front of the
    link as a band).
  * every amazon.com link gets tag=nathan120e-20 and rel="sponsored nofollow noopener".
Across the post:
  * a post with Amazon links but no "As an Amazon Associate we earn from qualifying
    purchases." line gets <p class="disclosure">...</p> right before the first Amazon
    link's block (plus the .disclosure CSS rule if the page lacks it).

Usage:
  python3 scripts/journal_guard.py            fix public/blog-*.html, print changes, exit 0
  python3 scripts/journal_guard.py --check    change nothing, exit 1 if a fix is needed
  python3 scripts/journal_guard.py FILE|DIR   run on other files (e.g. test copies)

Standard library only; works on Python 3.8+ (Pages build image v2: 3.11, v3: 3.13).
"""
import argparse
import glob
import html
import os
import re
import sys
from urllib.parse import parse_qs, urlsplit

TAG = "nathan120e-20"
REL = "sponsored nofollow noopener"
CTA = "Check price on Amazon"
DISCLOSURE = "As an Amazon Associate we earn from qualifying purchases."
DISCLOSURE_HTML = '<p class="disclosure">%s</p>' % DISCLOSURE
DISCLOSURE_CSS = ".prose .disclosure{font-size:.9rem;color:var(--cream-45);margin-bottom:28px}"

# Same cut-offs and labels as BANDS / band() in scripts/build_catalog.py.
BANDS = [(25, "Under $25"), (50, "$25 to $50"), (100, "$50 to $100"), (None, "Over $100")]


def band(price):
    for top, label in BANDS:
        if top is None or price <= top:
            return label


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "source", "track", "wbr"}
BLOCKS = {"li", "p", "td", "th", "dd", "dt", "figcaption", "blockquote",
          "h1", "h2", "h3", "h4", "h5", "h6"}
TOKEN = re.compile(
    r"<!--.*?-->"
    r"|<(script|style|template)\b[^>]*>.*?</\1\s*>"
    r"|<(/?)([a-zA-Z][\w-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>",
    re.S | re.I)
ATTR = r"""(?<![\w-])%s\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))"""

NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?"
DASH = r"(?:-|\u2013|\u2014|&ndash;|&mdash;|&#821[12];|\s+to\s+)"
# A fixed price: optional "about"/"~", $N, optional "- $M" range. Not "$100+".
PRICE = re.compile(
    r"(?:(?:~|&#126;)\s*|\b(?:about|around|approx\.?|approximately|roughly|only|just)\s+)?"
    r"(?<![\w$])(?:US)?\$(" + NUM + r")"
    r"(?:" + DASH + r"(?:US)?\$?(" + NUM + r"))?"
    r"(?![\d+])",
    re.I)
# Budget wording and the bands themselves: never touched.
PROTECT = re.compile(
    r"\b(?:under|below|over|above|less\s+than|more\s+than|up\s+to|budget(?:\s+of)?"
    r"|spend(?:ing)?|within)\s+(?:US)?\$" + NUM + r"\+?"
    r"|\$25\s+to\s+\$50|\$50\s+to\s+\$100",
    re.I)
BAND_TEXT = re.compile(r"under \$25|\$25 to \$50|\$50 to \$100|over \$100", re.I)
CTA_VERB = re.compile(r"^(?:buy|shop|order|get|grab|view|see|check|find|available|click"
                      r"|purchase)\b", re.I)
CTA_WORDS = {"amazon", "amazon.com", "on amazon", "at amazon", "here", "link", "this",
             "buy", "buy it", "buy now", "buy it now", "shop", "shop now", "order now"}


class Element(object):
    __slots__ = ("name", "start", "open_end", "close_start", "end", "parent", "attrs")

    def __init__(self, name, start, open_end, parent, attrs):
        self.name, self.start, self.open_end = name, start, open_end
        self.close_start = self.end = None
        self.parent, self.attrs = parent, attrs


def parse(doc):
    """Very small HTML tree builder: element spans and parents, scripts/styles skipped."""
    els, stack = [], []

    def close(el, at_start, at_end):
        el.close_start, el.end = at_start, at_end

    for m in TOKEN.finditer(doc):
        if m.group(3) is None:
            continue  # comment / script / style / template
        closing, name, attrs = m.group(2) == "/", m.group(3).lower(), m.group(4) or ""
        if not closing:
            # Implicitly close an open <p> or <li> when a sibling of the same kind starts.
            if stack and name in ("p", "li") and stack[-1].name == name:
                close(stack.pop(), m.start(), m.start())
            el = Element(name, m.start(), m.end(), stack[-1] if stack else None, attrs)
            els.append(el)
            if name not in VOID and not attrs.rstrip().endswith("/"):
                stack.append(el)
            else:
                close(el, m.end(), m.end())
        else:
            for i in range(len(stack) - 1, -1, -1):
                if stack[i].name == name:
                    while len(stack) > i + 1:
                        close(stack.pop(), m.start(), m.start())
                    close(stack.pop(), m.start(), m.end())
                    break
    for el in stack:
        close(el, len(doc), len(doc))
    return els


def attr(attrs, name):
    m = re.search(ATTR % name, attrs, re.I)
    if not m:
        return None, None
    val = next(g for g in m.groups() if g is not None)
    return val, m


def is_amazon(href):
    try:
        host = (urlsplit(html.unescape(href.strip())).hostname or "").lower()
    except ValueError:
        return False
    return host in ("amazon.com", "www.amazon.com", "smile.amazon.com")


def text_of(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def fix_prices(fragment, log):
    """Replace fixed prices with bands in the text (not the tags) of an HTML fragment."""
    parts = re.split(r"(<[^>]*>)", fragment)
    for i in range(0, len(parts), 2):
        s = parts[i]
        if "$" not in s:
            continue
        protected = [m.span() for m in PROTECT.finditer(s)]
        out, pos = [], 0
        for m in PRICE.finditer(s):
            a, b = m.span()
            if any(pa < b and a < pb for pa, pb in protected):
                continue
            nums = [float(g.replace(",", "")) for g in m.groups() if g]
            label = band(max(nums))
            before, after = s[pos:a], s[b:]
            if before.endswith("(") and after.startswith(")"):
                before, a, b, repl = before[:-1], a - 1, b + 1, "(%s)" % label
            elif s[:a].rfind("(") > s[:a].rfind(")"):
                repl = label  # already inside brackets: "(~$40, pack of 2)"
            else:
                repl = "(%s)" % label
            log.append("price %r -> %r" % (html.unescape(s[a:b]), repl))
            out.append(before)
            out.append(repl)
            pos = b
        if out:
            out.append(s[pos:])
            parts[i] = "".join(out)
    return "".join(parts)


def fix_link_tag(tag, log):
    """Return the <a ...> start tag with the affiliate tag and rel attribute in place."""
    href, m = attr(tag, "href")
    if href is None or m is None:
        return tag
    new_href = href
    q = parse_qs(urlsplit(html.unescape(href)).query)
    if q.get("tag") != [TAG]:
        if "tag" in q:
            new_href = re.sub(r"(?<=[?&;])tag=[^&#\"']*", "tag=" + TAG, href)
            log.append("affiliate tag %r -> %r" % (q["tag"][0], TAG))
        else:
            base, hash_, frag = href.partition("#")
            sep = ("&amp;" if "&amp;" in base or "&" not in base else "&") if "?" in base else "?"
            if base.endswith("?") or base.endswith("&amp;") or base.endswith("&"):
                sep = ""
            new_href = base + sep + "tag=" + TAG + hash_ + frag
            log.append("affiliate tag added")
        tag = tag[:m.start()] + 'href="%s"' % new_href.replace('"', "&quot;") + tag[m.end():]
    rel, m = attr(tag, "rel")
    if rel is None:
        tag = tag[:-1].rstrip("/ ") + ' rel="%s">' % REL
        log.append('rel="%s" added' % REL)
    elif rel != REL:
        tag = tag[:m.start()] + 'rel="%s"' % REL + tag[m.end():]
        log.append("rel %r -> %r" % (rel, REL))
    return tag


def link_text_needs_cta(text):
    """True when the visible link text is a price or a generic buy phrase, not a product name."""
    t = text.strip(" .!:>\u00bb\u2192-")
    if t.lower().startswith(CTA.lower()):
        return False  # already compliant, e.g. "Check price on Amazon for AeroPress"
    low = t.lower()
    bare = BAND_TEXT.sub("", low)
    bare = re.sub(r"[()~,]|\b(?:on|at|from|for|only|just|about|approx\.?|amazon(?:\.com)?"
                  r"|us|usd)\b", " ", bare).strip()
    if not bare:
        return True  # nothing but a price / band / "on Amazon"
    if low in CTA_WORDS:
        return True
    if re.match(r"(?:buy|shop|order|purchase)\b", low) and len(low.split()) <= 5:
        return True  # "Buy it here", "Shop now"
    return bool(CTA_VERB.match(low)) and ("amazon" in low or "price" in low
                                         or bool(BAND_TEXT.search(low)))


def fix_block(block, log):
    block = fix_prices(block, log)
    out, pos = [], 0
    for m in re.finditer(r"<a\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>", block, re.I):
        href, _ = attr(m.group(0), "href")
        if not href or not is_amazon(href):
            continue
        close = re.compile(r"</a\s*>", re.I).search(block, m.end())
        if not close:
            continue
        tag = fix_link_tag(m.group(0), log)
        inner = block[m.end():close.start()]
        text = text_of(inner)
        prefix = ""
        if link_text_needs_cta(text):
            inner = CTA
            log.append("link text %r -> %r" % (text, CTA))
            found = BAND_TEXT.search(text)
            rest = text_of(block[:m.start()] + block[close.end():])
            if found and not BAND_TEXT.search(rest):
                prefix = "(%s) " % next(l for _, l in BANDS if l.lower() == found.group(0).lower())
        out.append(block[pos:m.start()])
        out.append(prefix + tag + inner + close.group(0))
        pos = close.end()
    out.append(block[pos:])
    return "".join(out)


def amazon_links(els):
    return [e for e in els if e.name == "a" and is_amazon(attr(e.attrs, "href")[0] or "")]


def block_of(el):
    p = el.parent
    while p is not None and p.name not in BLOCKS:
        p = p.parent
    return p or el.parent or el


def is_container(el):
    if el.name in ("article", "main", "body"):
        return True
    cls = (attr(el.attrs, "class")[0] or "").split()
    return any(c in ("prose", "content", "post-body", "entry-content", "article-body")
               for c in cls)


def add_disclosure(doc, log):
    if DISCLOSURE in " ".join(html.unescape(re.sub(r"<[^>]+>", " ", doc)).split()):
        return doc
    els = parse(doc)
    links = amazon_links(els)
    if not links:
        return doc
    node = links[0]
    while node.parent is not None and not is_container(node.parent):
        node = node.parent
    if node.parent is None:  # no content container: use the link's own block
        node = block_of(links[0])
        if node.name in ("li", "dd", "dt") and node.parent is not None:
            node = node.parent
        while node.name in ("td", "th", "tr", "tbody", "thead") and node.parent is not None:
            node = node.parent
    line_start = doc.rfind("\n", 0, node.start) + 1
    indent = doc[line_start:node.start]
    indent = indent if not indent.strip() else ""
    joiner = "\n" + indent if indent or line_start == node.start else " "
    doc = doc[:node.start] + DISCLOSURE_HTML + joiner + doc[node.start:]
    log.append("disclosure inserted before the first Amazon link's <%s>" % node.name)
    styles = re.findall(r"<style\b[^>]*>(.*?)</style\s*>", doc, re.S | re.I)
    if not any(".disclosure" in s for s in styles):
        m = re.search(r"</style\s*>", doc, re.I)
        if m:
            doc = doc[:m.start()] + DISCLOSURE_CSS + "\n" + doc[m.start():]
            log.append(".disclosure CSS rule added")
    return doc


def notes_for(doc):
    """Things worth a human look that the guard does not change."""
    notes = []
    body = doc[doc.lower().find("<body"):] if "<body" in doc.lower() else doc
    for m in re.finditer(r"<a\b[^>]*href=[\"']?https?://(?:amzn\.to|a\.co)/", body, re.I):
        notes.append("short Amazon link (tag cannot be checked): %s" % m.group(0)[:90])
    stripped = TOKEN.sub(lambda m: "" if m.group(1) else m.group(0), body)
    for e in [e for e in parse(stripped) if e.name in BLOCKS]:
        inner = stripped[e.open_end:e.close_start or e.open_end]
        if re.search(r"<(?:li|p|td|th|dd|dt|h\d|blockquote|figcaption)\b", inner, re.I):
            continue
        text = text_of(inner)
        for m in re.finditer(r"(?:~|\b(?:about|around|approx\.?|approximately|roughly)\s+)"
                             r"(?:US)?\$" + NUM, text, re.I):
            notes.append("fixed price in prose (not changed): ...%s..."
                         % text[max(0, m.start() - 40):m.end() + 30])
    return notes


def guard(doc):
    log = []
    els = parse(doc)
    blocks = sorted({(b.start, b.end) for b in (block_of(a) for a in amazon_links(els))})
    outer = []
    for s, e in blocks:  # keep the outermost blocks only
        if outer and s < outer[-1][1]:
            continue
        outer.append((s, e))
    out, pos = [], 0
    for s, e in outer:
        out.append(doc[pos:s])
        out.append(fix_block(doc[s:e], log))
        pos = e
    out.append(doc[pos:])
    doc = add_disclosure("".join(out), log)
    return doc, log


def targets(paths, root):
    if not paths:
        return sorted(glob.glob(os.path.join(root, "public", "blog-*.html")))
    files = []
    for p in paths:
        if os.path.isdir(p):
            files.extend(sorted(glob.glob(os.path.join(p, "blog-*.html"))))
        else:
            files.append(p)
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="change nothing; exit 1 if any post needs a fix")
    ap.add_argument("paths", nargs="*", help="files or directories (default: public/blog-*.html)")
    args = ap.parse_args(argv)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = targets(args.paths, root)
    changed = failed = 0
    for path in files:
        name = os.path.relpath(path, root) if not args.paths else path
        try:
            with open(path, encoding="utf-8", newline="") as f:
                doc = f.read()
            new, log = guard(doc)
            if new != doc:
                changed += 1
                print("%s %s:" % ("would fix" if args.check else "fixed", name))
                for line in log:
                    print("  - " + line)
                if not args.check:
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(new)
            for note in notes_for(new):
                print("note %s: %s" % (name, note))
        except Exception as exc:  # never break a deploy on one odd file
            failed += 1
            print("journal_guard: could not process %s: %s" % (name, exc), file=sys.stderr)
    verb = "need fixes" if args.check else "fixed"
    print("journal_guard: %d post(s) checked, %d %s%s" % (
        len(files), changed, verb, ", %d failed" % failed if failed else ""))
    if args.check and (changed or failed):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
