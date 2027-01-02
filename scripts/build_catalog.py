#!/usr/bin/env python3
"""Build the static gift catalogue.

Reads data/products.py and writes:
  public/gifts/index.html          hub page listing every guide
  public/gifts/<slug>.html         one page per guide (served at /gifts/<slug>)
  public/data/products.json        the catalogue as JSON (for the homepage / AI later)
  public/sitemap.xml               every page in public/
  lib/catalog.js                   compact catalogue imported by functions/api/gift.js
  public/index.html (PROD block)   the homepage "Curated" grid (HOMEPAGE_PICKS), also pre-rendered
                                   as HTML (PGRID block) so crawlers see it, + FAQPage JSON-LD (FAQLD)
  public/blog-*.html (BLOGMETA)    share tags + BlogPosting/BreadcrumbList JSON-LD, plus FAQPage JSON-LD
                                   when the post has a <details> FAQ between <!-- FAQ:START/END --> markers
  public/blog-*.html (TOPPICKS)    Amazon disclosure + "Our top picks" box (TOP_PICKS) in posts with the markers
  public/index.html (SEASON)       the seasonal strip (SEASON), also shown on the guides in SEASON["pages"]
  public/llms.txt                  site summary for AI assistants (llmstxt.org)
  every public/**/*.html           gets the AdSense Auto ads script if it is missing

Styles come from public/blog.html so the guides always match the site design.
Run after editing data/products.py:  python3 scripts/build_catalog.py
"""
import datetime
import html
import json
import os
import pathlib
import re
import sys
from urllib.parse import quote_plus

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
SITE = "https://askgifty.com"
AMZ_TAG = "nathan120e-20"
# The year in guide titles/descriptions and the footer comes from the build date, so the
# daily rebuild flips it on 1 January. GIFTY_BUILD_DATE=2027-01-01 fakes the date for a test build.
TODAY = (datetime.date.fromisoformat(os.environ["GIFTY_BUILD_DATE"]) if os.environ.get("GIFTY_BUILD_DATE")
         else datetime.date.today())
YEAR = TODAY.year
# The Christmas guide keeps its season's year until the next season starts (September).
XMAS_YEAR = TODAY.year if TODAY.month >= 9 else TODAY.year - 1
# Google AdSense Auto ads (owner's publisher id; /ads.txt must list the same pub id).
ADSENSE = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
           '?client=ca-pub-3313059686726592" crossorigin="anonymous"></script>')
# Favicons for browsers and Google Search (files live in public/: favicon.ico, favicon.svg, PNGs, manifest).
FAVICON_LINKS = ('<link rel="icon" href="/favicon.ico" sizes="48x48">\n'
         '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
         '<link rel="icon" href="/favicon-96x96.png" type="image/png" sizes="96x96">\n'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
         '<link rel="manifest" href="/site.webmanifest">')

sys.path.insert(0, str(ROOT / "data"))
from products import P  # noqa: E402

# Rows are (name, price, q, why, tags) plus an optional 6th field: the Amazon ASIN.
# With an ASIN the product links to amazon.com/dp/ASIN instead of a search.
PRODUCTS = [
    {"name": r[0], "price": r[1], "q": r[2], "why": r[3], "tags": r[4].split(),
     "asin": r[5] if len(r) > 5 else None}
    for r in P
]
for _p in PRODUCTS:
    if _p["asin"] is not None and not re.fullmatch(r"[A-Z0-9]{10}", _p["asin"]):
        sys.exit(f"{_p['name']}: bad ASIN {_p['asin']!r}")

# Amazon's Associates rules allow exact prices only from its API (refreshed within 24 h),
# so pages show a price band instead. The approximate number stays internal (filters, AI budget).
BANDS = [(25, "Under $25"), (50, "$25 to $50"), (100, "$50 to $100"), (None, "Over $100")]
CTA = "Check price on Amazon"


def band(price):
    for top, label in BANDS:
        if top is None or price <= top:
            return label


def price_span(lo, hi):
    """Price range of a list in band words (for descriptions), e.g. 'from under $25 to over $100'."""
    ceil = lambda x: next((t for t, _ in BANDS if t and x <= t), None)
    if hi <= 100:
        return f"all under ${ceil(hi)}"
    if lo > 100:
        return "all over $100"
    if lo <= 50:
        return f"from under ${ceil(lo)} to over $100"
    return "from about $100 up"

# Top picks box (3 items right under the H1) and Amazon product links (/dp/ASIN) on the priority pages.
# Keys are guide slugs or Journal post file stems; the posts carry <!-- TOPPICKS:START/END --> markers.
TOP_PICKS = {
    "for-dad": ["Leatherman Wave+ Multi-Tool", "YETI Rambler 20 oz Tumbler", "Ember Mug 2 (10 oz)"],
    "for-her": ["Kindle Paperwhite", "Barefoot Dreams CozyChic Throw", "Laneige Lip Sleeping Mask"],
    "for-him": ["Sony WH-1000XM5 Headphones", "AeroPress Original Coffee Maker", "Leatherman Wave+ Multi-Tool"],
    "for-couples": ["Catan Board Game", "Ticket to Ride Board Game", "Polaroid Now Gen 2"],
    "for-coworkers": ["LEGO Bonsai Tree", "Codenames", "YETI Rambler 20 oz Tumbler"],
    "under-50": ["Lodge 12\" Cast Iron Skillet", "AeroPress Original Coffee Maker", "LEGO Bonsai Tree"],
    "for-kids": ["Magna-Tiles 32-Piece Set", "LEGO Classic Large Creative Brick Box", "Snap Circuits Jr."],
    "blog-valentines-day-gifts-for-him": ["AeroPress Original Coffee Maker", "Bellroy Slim Sleeve Wallet",
                                          "Sony WH-1000XM5 Headphones"],
    "blog-birthday-gifts-right-after-christmas": ["Hatch Restore 3 Sunrise Alarm", "LEGO Botanical Flower Bouquet",
                                                  "Barefoot Dreams CozyChic Throw"],
}

# Seasonal strip: ONE place to change it (e.g. switch to Easter on 15 February).
# pages = guide slugs that show it; the homepage always shows it (<!-- SEASON:START/END --> in index.html).
SEASON = {
    "title": "Valentine's picks",
    "links": [("/blog-valentines-day-gifts-for-her", "Valentine's gifts for her"),
              ("/blog-valentines-day-gifts-for-him", "Valentine's gifts for him"),
              ("/gifts/for-couples", "Gifts for couples"),
              ("/gifts/under-50", "Gifts under $50")],
    "pages": ["for-her", "for-him", "for-couples"],
}

DISCLOSURE = "As an Amazon Associate we earn from qualifying purchases."

# slug, group, label (used in "Gifts for …"), selector, title, intro
GUIDES = [
    # by person
    ("for-dad", "person", "Dad", lambda p: "dad" in p["tags"],
     "Gifts for Dad", "From the coffee ritual to the weekend project, these are gifts dads actually use — not another novelty mug."),
    ("for-mom", "person", "Mom", lambda p: "mom" in p["tags"],
     "Gifts for Mom", "Thoughtful, useful and a little indulgent: gifts that say you pay attention to what she loves."),
    ("for-him", "person", "Him", lambda p: "him" in p["tags"],
     "Gifts for Him", "For boyfriends, husbands, brothers and friends — practical upgrades and fun extras he will reach for daily."),
    ("for-her", "person", "Her", lambda p: "her" in p["tags"],
     "Gifts for Her", "For girlfriends, wives, sisters and friends — cosy, beautiful and genuinely useful picks."),
    ("for-kids", "person", "Kids", lambda p: "kids" in p["tags"],
     "Gifts for Kids", "Toys, books and creative kits that keep kids busy, curious and away from screens (mostly)."),
    ("for-teens", "person", "Teens", lambda p: "teens" in p["tags"],
     "Gifts for Teens", "The gadgets, games and room upgrades teenagers actually want this year."),
    ("for-coworkers", "person", "Coworkers", lambda p: "coworker" in p["tags"],
     "Gifts for Coworkers", "Office-appropriate gifts that still feel personal — perfect for Secret Santa and farewells."),
    ("for-couples", "person", "Couples", lambda p: "couple" in p["tags"] or "anniversary" in p["tags"],
     "Gifts for Couples", "Gifts made for two: date nights, shared hobbies and keepsakes."),
    # by interest
    ("for-coffee-lovers", "interest", "Coffee & Tea Lovers", lambda p: {"coffee", "tea"} & set(p["tags"]),
     "Gifts for Coffee & Tea Lovers", "Brewers, grinders and mugs that turn the morning cup into the best part of the day."),
    ("for-book-lovers", "interest", "Book Lovers", lambda p: "books" in p["tags"],
     "Gifts for Book Lovers", "E-readers, reading lights and great books for people who always have one on the go."),
    ("for-home-cooks", "interest", "Home Cooks", lambda p: "cooking" in p["tags"],
     "Gifts for Home Cooks", "Kitchen tools and cookbooks that serious and casual cooks will use every week."),
    ("for-gamers", "interest", "Gamers", lambda p: "gaming" in p["tags"],
     "Gifts for Gamers", "Controllers, headsets and board games for video gamers and game-night hosts."),
    ("for-travelers", "interest", "Travelers", lambda p: "travel" in p["tags"],
     "Gifts for Travelers", "Smart gear that makes packing lighter, flights calmer and trips smoother."),
    ("for-fitness-lovers", "interest", "Fitness Lovers", lambda p: "fitness" in p["tags"],
     "Gifts for Fitness Lovers", "Recovery tools, trackers and gear for runners, lifters and yogis."),
    ("self-care-gifts", "interest", "Self-Care Lovers", lambda p: "wellness" in p["tags"],
     "Self-Care Gifts", "Cosy, calming gifts that tell someone to slow down and look after themselves."),
    ("for-gardeners", "interest", "Gardeners", lambda p: "garden" in p["tags"],
     "Gifts for Gardeners", "For green thumbs indoors and out — tools, smart gardens and plants that never die."),
    ("for-tech-lovers", "interest", "Tech Lovers", lambda p: "tech" in p["tags"],
     "Gifts for Tech Lovers", "Gadgets that are genuinely useful, not just shiny."),
    ("for-artists", "interest", "Artists & Makers", lambda p: "art" in p["tags"],
     "Gifts for Artists & Makers", "Supplies and kits for painters, crafters and anyone who loves to make things."),
    ("for-music-lovers", "interest", "Music Lovers", lambda p: "music" in p["tags"],
     "Gifts for Music Lovers", "Speakers, turntables and instruments for people who always have a song playing."),
    ("for-outdoor-lovers", "interest", "Outdoor Lovers", lambda p: "outdoors" in p["tags"],
     "Gifts for Outdoor Lovers", "Gear for hikers, campers, anglers and golfers."),
    ("for-photographers", "interest", "Photographers", lambda p: "photo" in p["tags"],
     "Gifts for Photographers", "Instant cameras, printers and clever accessories for anyone who loves taking pictures."),
    ("for-wine-and-whiskey-lovers", "interest", "Wine & Whiskey Lovers", lambda p: "drinks" in p["tags"],
     "Gifts for Wine & Whiskey Lovers", "Glassware, gadgets and kits for the home bar and the wine rack."),
    ("for-pet-lovers", "interest", "Pet Lovers", lambda p: "pets" in p["tags"],
     "Gifts for Pet Lovers", "Gifts for the pet — and for the person who loves them."),
    # by budget
    ("under-25", "budget", "Under $25", lambda p: p["price"] <= 25,
     "Gifts Under $25", "Small price, big smile: thoughtful gifts that do not feel cheap."),
    ("under-50", "budget", "Under $50", lambda p: p["price"] <= 50,
     "Gifts Under $50", "The sweet spot for birthdays, Secret Santa and just-because gifts."),
    ("under-100", "budget", "Under $100", lambda p: p["price"] <= 100,
     "Gifts Under $100", "Quality gifts that feel special without breaking the bank."),
    ("luxury-gifts", "budget", "Splurge ($150+)", lambda p: p["price"] >= 150,
     "Luxury Gifts", "When it is a big birthday, an anniversary or someone who deserves the best."),
    # by occasion
    ("anniversary-gifts", "occasion", "Anniversary", lambda p: "anniversary" in p["tags"] or "couple" in p["tags"],
     "Anniversary Gifts", "Romantic, personal and practical gifts to celebrate another year together."),
    ("housewarming-gifts", "occasion", "Housewarming", lambda p: "housewarming" in p["tags"],
     "Housewarming Gifts", "Gifts that help a new place feel like home from day one."),
]
# Homepage "Curated right now" grid, in this order. Filters: under50, luxury ($100+), her, him.
HOMEPAGE_PICKS = [
    ("Ember Mug 2 (10 oz)", "Best seller"), ("Kindle Paperwhite", ""), ("Diptyque Baies Candle", "Editor's pick"),
    ("LEGO Bonsai Tree", "Trending"), ("Fujifilm Instax Mini 12", ""), ("Theragun Mini", ""),
    ("Lodge 12\" Cast Iron Skillet", "Under $50"), ("Sony WH-1000XM5 Headphones", ""),
    ("Barefoot Dreams CozyChic Throw", ""), ("Leatherman Wave+ Multi-Tool", ""),
    ("Tea Forte Loose Tea Sampler", ""), ("Bellroy Slim Sleeve Wallet", ""),
]

# Hand-written, sectioned guides: (slug, title, h1 html, intro, [(section, blurb, [product names])]).
EDITORIALS = [
    ("christmas-gifts", "Christmas Gift Guide", "The Christmas <em>gift guide</em>",
     "Nearly fifty gifts we would actually be happy to unwrap — sorted by who they are for, from stocking stuffers to the big one under the tree.",
     [
        ("For her", "Cosy, beautiful and genuinely useful — for partners, mums, sisters and friends.",
         ["Barefoot Dreams CozyChic Throw", "Diptyque Baies Candle", "Kindle Paperwhite", "Slip Silk Pillowcase",
          "Kendra Scott Elisa Pendant Necklace", "Vitruvi Stone Diffuser", "UGG Scuffette II Slippers"]),
        ("For him", "Practical upgrades he will use every week (and quietly love).",
         ["Leatherman Wave+ Multi-Tool", "Bellroy Slim Sleeve Wallet", "Sony WH-1000XM5 Headphones",
          "ThermoWorks Thermapen ONE", "Glencairn Whisky Glass (Set of 2)", "YETI Rambler 20 oz Tumbler",
          "Solo Stove Ranger 2.0 Fire Pit"]),
        ("For mom & dad", "Thoughtful gifts for the people who are impossible to buy for.",
         ["Aura Carver Digital Photo Frame", "Ember Mug 2 (10 oz)", "Le Creuset Signature Dutch Oven (5.5 qt)",
          "Audible Gift Membership", "Celestron Nature DX 8x42 Binoculars", "AeroGarden Harvest",
          "Bird Buddy Smart Bird Feeder", "Canon SELPHY CP1500 Photo Printer"]),
        ("For kids", "Toys that get played with long after Boxing Day.",
         ["Magna-Tiles 32-Piece Set", "LEGO Classic Large Creative Brick Box", "Yoto Mini Player",
          "Snap Circuits Jr.", "National Geographic Rock Tumbler Kit", "Micro Kickboard Maxi Scooter"]),
        ("For teens", "The gifts teenagers actually ask for.",
         ["Fujifilm Instax Mini 12", "Apple AirPods Pro 2", "Govee RGB LED Strip Lights",
          "JBL Flip 6 Bluetooth Speaker", "Nintendo Switch OLED", "Stanley Quencher H2.0 40 oz"]),
        ("Stocking stuffers under $25", "Small, clever and fun to find on Christmas morning.",
         ["Laneige Lip Sleeping Mask", "Glocusent LED Neck Reading Light", "Exploding Kittens Card Game",
          "Carhartt Acrylic Watch Hat", "Kitsch Satin Pillowcase", "Microplane Classic Zester",
          "Squishmallows 16\" Plush", "KONG Classic Dog Toy",
          "Fujifilm Instax Mini Film (40 Sheets)", "Vacu Vin Wine Saver Pump", "W&P Carry On Cocktail Kit"]),
        ("For the whole family", "Gifts that bring everyone together after dinner.",
         ["Catan Board Game", "Ticket to Ride Board Game", "Codenames", "Nespresso Vertuo Pop"]),
     ]),
]

GROUPS = [("person", "By person"), ("interest", "By interest"),
          ("budget", "By budget"), ("occasion", "By occasion")]

# outline icons (24px grid, stroke) — one per product family
ICONS = {
    "coffee": '<path d="M4 8h12v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V8z"/><path d="M16 10h2a2 2 0 0 1 0 4h-2"/><path d="M8 3v2M12 3v2"/>',
    "books": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2V5z"/><path d="M4 19a2 2 0 0 1 2-2h13"/>',
    "cooking": '<path d="M3 11h14v4a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4v-4z"/><path d="M17 13h4"/><path d="M7 7c0-1 1-1 1-2M11 7c0-1 1-1 1-2"/>',
    "gaming": '<rect x="2" y="7" width="20" height="11" rx="5"/><path d="M7 11v3M5.5 12.5h3"/><circle cx="16" cy="11.5" r=".8"/><circle cx="18" cy="13.5" r=".8"/>',
    "travel": '<path d="M2 16l20-7-3-2-7 2-5-4-2 1 3 5-4 1-2-1-1 1z"/><path d="M3 21h18"/>',
    "fitness": '<path d="M6 7v10M18 7v10M3 10v4M21 10v4M6 12h12"/>',
    "wellness": '<path d="M12 21c-4-3-8-6.5-8-11a4 4 0 0 1 8-1 4 4 0 0 1 8 1c0 4.5-4 8-8 11z"/>',
    "garden": '<path d="M12 21V11"/><path d="M12 11C12 7 9 4 4 4c0 4 3 7 8 7z"/><path d="M12 13c0-3 2.5-5.5 7-5.5 0 3.5-2.5 5.5-7 5.5z"/>',
    "tech": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "art": '<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 2-2s-1-1.5-1-2.5S14 15 15 15h2a4 4 0 0 0 4-4c0-4.4-4-8-9-8z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
    "music": '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
    "pets": '<circle cx="5" cy="10" r="2"/><circle cx="9" cy="5.5" r="2"/><circle cx="15" cy="5.5" r="2"/><circle cx="19" cy="10" r="2"/><path d="M12 11c-3 0-6 4.5-6 7a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3c0-2.5-3-7-6-7z"/>',
    "photo": '<path d="M3 8a2 2 0 0 1 2-2h2l2-3h6l2 3h2a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><circle cx="12" cy="13" r="4"/>',
    "drinks": '<path d="M8 3h8l-1 8a3 3 0 0 1-6 0z"/><path d="M12 14v7M8 21h8"/>',
    "fashion": '<path d="M8 3l4 3 4-3 5 4-3 4-2-1v11H8V10l-2 1-3-4z"/>',
    "outdoors": '<path d="M3 20l6-11 4 6 3-4 5 9z"/><circle cx="17" cy="5" r="2"/>',
    "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    "kids": '<rect x="3" y="13" width="8" height="8" rx="1"/><rect x="13" y="13" width="8" height="8" rx="1"/><rect x="8" y="3" width="8" height="8" rx="1"/>',
    "gift": '<rect x="3" y="8" width="18" height="13" rx="1"/><path d="M3 12h18M12 8v13"/><path d="M12 8C10 4 6 4 6 6.5S10 8 12 8zM12 8c2-4 6-4 6-1.5S14 8 12 8z"/>',
}
ICON_ORDER = ["coffee", "books", "cooking", "gaming", "music", "pets", "photo", "garden",
              "fitness", "wellness", "art", "drinks", "fashion", "travel", "outdoors", "tech",
              "home", "kids"]
LABELS = {"coffee": "Coffee & tea", "tea": "Coffee & tea", "books": "Books", "cooking": "Kitchen",
          "gaming": "Games", "travel": "Travel", "fitness": "Fitness", "wellness": "Self-care",
          "garden": "Garden", "tech": "Tech", "art": "Creative", "music": "Music", "pets": "Pets",
          "photo": "Photo", "drinks": "Drinks", "fashion": "Style", "outdoors": "Outdoors",
          "home": "Home", "kids": "Kids"}


def kind(p):
    tags = set(p["tags"]) | ({"coffee"} if "tea" in p["tags"] else set())
    for k in ICON_ORDER:
        if k in tags:
            return k
    return "gift"


def icon(k, size=44):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[k]}</svg>')


def amz(q):
    return f"https://www.amazon.com/s?k={quote_plus(q)}&tag={AMZ_TAG}"


def dp(asin):
    return f"https://www.amazon.com/dp/{asin}?tag={AMZ_TAG}"


def link(p):
    """Product page when the ASIN is known and checked, otherwise an Amazon search."""
    return dp(p["asin"]) if p.get("asin") else amz(p["q"])


def e(s):
    return html.escape(str(s), quote=True)


def base_css():
    src = (PUBLIC / "blog.html").read_text()
    m = re.search(r"<style>(.*?)</style>", src, re.S)
    if not m:
        sys.exit("could not read styles from public/blog.html")
    return m.group(1)


EXTRA_CSS = """
/* ── gift guides ── */
.ask{display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;
  background:var(--cocoa-soft);border-radius:26px;padding:22px 26px;margin-bottom:30px}
.ask p{color:var(--cream-70);font-size:.95rem;margin:0}
.ask b{color:var(--cream);font-weight:600}
.ggrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:clamp(12px,1.6vw,18px)}
.gcard{background:var(--cocoa-soft);border-radius:26px;overflow:hidden;text-decoration:none;
  color:var(--cream);display:flex;flex-direction:column;transition:transform .5s var(--spring),background .4s,color .4s}
.gcard:hover{transform:translateY(-6px);background:var(--cream);color:var(--ink)}
.gcard-top{height:120px;display:flex;align-items:center;justify-content:center;color:var(--ink)}
.gcard:nth-child(3n+1) .gcard-top{background:var(--blaze);color:var(--cream)}
.gcard:nth-child(3n+2) .gcard-top{background:var(--lilac)}
.gcard:nth-child(3n+3) .gcard-top{background:var(--butter)}
.gcard-bd{padding:20px 22px 22px;flex:1;display:flex;flex-direction:column}
.gcard-cat{font-size:.64rem;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--blaze);margin-bottom:9px}
.gcard-nm{font-family:var(--serif);font-size:1.32rem;line-height:1.12;margin-bottom:9px}
.gcard-ds{font-size:.86rem;opacity:.68;line-height:1.65;flex:1;margin-bottom:16px}
.gcard-ft{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px 12px}
.gcard-pr{font-family:var(--serif);font-size:1.2rem;color:var(--butter);white-space:nowrap}
.gcard:hover .gcard-pr{color:var(--blaze)}
.gcard-go{font-size:.78rem;font-weight:600;opacity:.75;white-space:nowrap}
.gcard.hide{display:none}
.note{font-size:.78rem;color:var(--cream-45);margin-top:22px}
.related{display:flex;flex-wrap:wrap;gap:8px}
.pill{display:inline-block;border:1.5px solid var(--cream-22);color:var(--cream-70);text-decoration:none;
  padding:10px 18px;border-radius:100px;font-size:.84rem;transition:all .3s var(--spring)}
.pill:hover{background:var(--cream);color:var(--ink);border-color:var(--cream)}
.pill small{opacity:.55;margin-left:6px}
.sec-t{font-family:var(--serif);font-size:clamp(1.6rem,3.4vw,2.4rem);margin:54px 0 18px;letter-spacing:-.015em}
.hubgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.hub{background:var(--cocoa-soft);border-radius:22px;padding:22px 24px;text-decoration:none;color:var(--cream);
  display:flex;align-items:center;gap:16px;transition:all .4s var(--spring)}
.hub:hover{background:var(--cream);color:var(--ink);transform:translateY(-4px)}
.hub span{font-family:var(--serif);font-size:1.25rem;line-height:1.1}
.hub small{display:block;font-family:var(--sans);font-size:.75rem;opacity:.55;margin-top:4px}
.hub svg{flex:none;color:var(--blaze)}
@media(max-width:560px){nav{padding:0 16px}.nav-links{gap:13px}.nav-links a{font-size:.78rem}.logo{font-size:1.45rem}.nav-links li:first-child{display:none}}
.season{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 30px}
.season-t{font-size:.66rem;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--blaze);margin-right:8px}
"""

# Shared by the guides (via EXTRA_CSS) and the Journal posts that have a top-picks box
# (inserted into their <head> by top_picks_posts()).
TOPPICKS_CSS = """
/* ── Amazon disclosure + top picks box ── */
.aff{font-size:.82rem;color:var(--cream-70);line-height:1.6;margin:14px 0 0}
.tp{background:var(--cocoa-soft);border-radius:26px;padding:clamp(20px,3vw,30px);margin:0 0 30px}
.tp-h{font-family:var(--serif);font-size:clamp(1.4rem,2.6vw,1.9rem);font-weight:400;line-height:1.1;margin:0 0 18px;letter-spacing:-.01em;color:var(--cream)}
.tp-list{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}
.tp-it{display:flex;gap:14px;align-items:flex-start;background:var(--cocoa);border-radius:20px;padding:18px;margin:0}
.tp-ic{flex:none;width:48px;height:48px;border-radius:14px;display:flex;align-items:center;justify-content:center;background:var(--blaze);color:var(--cream)}
.tp-it:nth-child(2) .tp-ic{background:var(--lilac);color:var(--ink)}
.tp-it:nth-child(3) .tp-ic{background:var(--butter);color:var(--ink)}
.tp-bd{min-width:0;flex:1;display:flex;flex-direction:column;gap:6px}
.tp-nm{font-family:var(--serif);font-size:1.2rem;line-height:1.15;color:var(--cream)}
.tp-ds{font-size:.84rem;color:var(--cream-70);line-height:1.6;margin:0}
.tp-ft{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px 12px;margin-top:4px}
.tp-pr{font-size:.78rem;font-weight:600;letter-spacing:.03em;color:var(--butter)}
.tp-go{font-size:.82rem;font-weight:600;color:var(--cream);text-decoration:none;border-bottom:1.5px solid var(--blaze);padding-bottom:1px}
.tp-go:hover,.tp-go:focus-visible{color:var(--blaze)}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap}
"""
EXTRA_CSS += TOPPICKS_CSS

NAV = """<nav id="nav">
  <a href="/" class="logo">Gifty</a>
  <ul class="nav-links">
    <li><a href="/#finder">Find</a></li>
    <li><a href="/gifts/"{now}>Gift ideas</a></li>
    <li><a href="/blog">Journal</a></li>
    <li><a href="/about">About</a></li>
    <li><a href="/contact">Contact</a></li>
  </ul>
</nav>"""

BLOBS = """<div id="blobs">
  <div class="blob b1"><svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">
    <path fill="#FF4A1C" d="M45.7,-58.2C58.3,-49.4,67.3,-34.6,71.2,-18.4C75.1,-2.2,73.9,15.4,66.4,29.5C58.9,43.6,45.1,54.2,30.1,61.3C15.1,68.4,-1.1,72,-16.6,68.7C-32.1,65.4,-46.9,55.2,-57.4,41.4C-67.9,27.6,-74.1,10.2,-72.4,-6.3C-70.7,-22.8,-61.1,-38.4,-48.2,-47.6C-35.3,-56.8,-19.1,-59.6,-1.9,-57.3C15.3,-55,33.1,-67,45.7,-58.2Z" transform="translate(100 100)"/></svg></div>
  <div class="blob b2"><svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">
    <path fill="#FF4A1C" d="M38.5,-52.8C50.9,-42.8,62.4,-31.9,67.3,-18.3C72.2,-4.7,70.5,11.6,63.8,25.3C57.1,39,45.4,50.1,32,56.9C18.6,63.7,3.5,66.2,-12.4,64.4C-28.3,62.6,-45,56.5,-55.9,44.6C-66.8,32.7,-71.9,15,-70.6,-1.7C-69.3,-18.4,-61.6,-34.1,-49.6,-44.7C-37.6,-55.3,-21.3,-60.8,-5.3,-58.3C10.7,-55.8,26.1,-62.8,38.5,-52.8Z" transform="translate(100 100)"/></svg></div>
</div>
<div class="veil"></div>"""


FOOTER_GUIDES = [
    ("christmas-gifts", "Christmas Gifts"), ("for-her", "Gifts for Her"), ("for-him", "Gifts for Him"),
    ("for-dad", "Gifts for Dad"), ("for-mom", "Gifts for Mom"), ("under-25", "Gifts Under $25"),
    ("under-50", "Gifts Under $50"), ("under-100", "Gifts Under $100"), ("anniversary-gifts", "Anniversary Gifts"),
]


def footer(guides):
    # Same list as the hand-written pages' footers (public/*.html). Christmas is an
    # editorial, not a GUIDES entry, so the list is spelled out here.
    occ = "".join(f'<li><a href="/gifts/{slug}">{e(label)}</a></li>' for slug, label in FOOTER_GUIDES)
    return f"""<footer>
  <div class="f-grid">
    <div>
      <a href="/" class="f-logo">Gifty</a>
      <p class="f-tag">AI-powered gift ideas for every person and every occasion. Free, no sign-up.</p>
    </div>
    <div class="f-col"><h4>Gift ideas</h4><ul>{occ}</ul></div>
    <div class="f-col"><h4>Company</h4><ul>
      <li><a href="/about">About</a></li><li><a href="/blog">Journal</a></li>
      <li><a href="/contact">Contact</a></li><li><a href="/affiliate">Affiliates</a></li></ul></div>
    <div class="f-col"><h4>Legal</h4><ul>
      <li><a href="/privacy">Privacy</a></li><li><a href="/cookies">Cookies</a></li>
      <li><a href="/terms">Terms</a></li><li><a href="/affiliate">Disclosure</a></li></ul></div>
  </div>
  <div class="f-bot">
    <span>&copy; {YEAR} Gifty. Some links are affiliate links &mdash; we earn a commission at no cost to you.
      As an Amazon Associate we earn from qualifying purchases.</span>
    <div class="f-legal"><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/cookies">Cookies</a>
      <a href="https://www.khomeriki.design/" rel="author" style="color:var(--cream-70)">Designed &amp; built by Nodari Khomeriki</a></div>
  </div>
</footer>"""


SCRIPT = """<script>
const nav=document.getElementById('nav'),prog=document.getElementById('prog');
addEventListener('scroll',()=>{nav.classList.toggle('stuck',scrollY>60);
  const m=document.body.scrollHeight-innerHeight;prog.style.width=(m>0?(scrollY/m)*100:0)+'%';},{passive:true});
const io=new IntersectionObserver(es=>{es.forEach(x=>{if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target)}})},
  {threshold:.1,rootMargin:'0px 0px -50px 0px'});
document.querySelectorAll('.rv').forEach(x=>io.observe(x));
document.querySelectorAll('.rf[data-max]').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('.rf[data-max]').forEach(x=>{x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b)});
  const lo=+b.dataset.min,hi=+b.dataset.max;
  document.querySelectorAll('.gcard').forEach(c=>{const p=+c.dataset.price;c.classList.toggle('hide',p<lo||p>hi)});
}));
</script>"""


def page(title, desc, path, body, now=False, jsonld=None):
    ld = f'<script type="application/ld+json">{json.dumps(jsonld)}</script>\n' if jsonld else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}">
{ADSENSE}
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/hero-poster.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Hanken+Grotesk:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>{base_css()}{EXTRA_CSS}</style>
{ld}</head>
<body>
<a href="#main" class="skip">Skip to content</a>
<div class="grain"></div>
<div id="prog"></div>
{BLOBS}
<div class="page">
{NAV.format(now=' class="now"' if now else '')}
{body}
{footer(GUIDES)}
</div>
{SCRIPT}
</body>
</html>
"""


def card(p):
    k = kind(p)
    return f"""<a class="gcard rv" data-price="{p['price']}" href="{e(link(p))}" target="_blank" rel="sponsored nofollow noopener">
  <div class="gcard-top">{icon(k)}</div>
  <div class="gcard-bd">
    <div class="gcard-cat">{e(LABELS.get(k, 'Gift'))}</div>
    <div class="gcard-nm">{e(p['name'])}</div>
    <div class="gcard-ds">{e(p['why'])}</div>
    <div class="gcard-ft"><div class="gcard-pr">{e(band(p['price']))}</div><div class="gcard-go">{CTA} &rarr;</div></div>
  </div></a>"""


def disclosure():
    return f'<p class="aff">{DISCLOSURE}</p>'


def top_picks(key):
    """The 'Our top picks' box for a priority page ('' if the page has none)."""
    names = TOP_PICKS.get(key)
    if not names:
        return ""
    byname = {p["name"]: p for p in PRODUCTS}
    missing = [n for n in names if n not in byname]
    if missing:
        sys.exit(f"TOP_PICKS[{key}]: unknown products {missing}")
    items = []
    for n in names:
        p = byname[n]
        items.append(
            f'<li class="tp-it"><span class="tp-ic">{icon(kind(p), 26)}</span><div class="tp-bd">'
            f'<div class="tp-nm">{e(p["name"])}</div><p class="tp-ds">{e(p["why"])}</p>'
            f'<div class="tp-ft"><span class="tp-pr">{e(band(p["price"]))}</span>'
            f'<a class="tp-go" href="{e(link(p))}" target="_blank" rel="sponsored nofollow noopener">'
            f'{CTA}<span class="vh"> for {e(p["name"])}</span> &rarr;</a></div></div></li>')
    return (f'<section class="tp" aria-labelledby="tp-{e(key)}"><h2 class="tp-h" id="tp-{e(key)}">Our top picks</h2>'
            f'<ol class="tp-list">{"".join(items)}</ol></section>')


def season_strip(key=None):
    """Seasonal links (SEASON). Guides pass their slug; the homepage calls it without one."""
    if key is not None and key not in SEASON["pages"]:
        return ""
    pills = "".join(f'<a class="pill" href="{e(u)}">{e(t)}</a>' for u, t in SEASON["links"] if u != f"/gifts/{key}")
    # a div, not <nav>: the site CSS styles every <nav> as the fixed top bar
    return (f'<div class="season" role="navigation" aria-label="{e(SEASON["title"])}"><span class="season-t">{e(SEASON["title"])}</span>'
            f'{pills}</div>')


# Per-guide meta descriptions that replace the template (matched to Search Console queries).
# {n} = number of products, {span} = price range in band words (price_span), so they stay true.
DESC_OVERRIDES = {
    "for-dad": "{n} unique gift ideas for dad, {span}: gifts for a father who loves coffee, "
               "weekend projects or the outdoors. Things dads actually use, not another novelty mug.",
    "for-her": "{n} gift ideas for her, {span}, for girlfriends, wives, sisters and friends. "
               "Cosy, beautiful and genuinely useful picks, sorted by budget.",
}


def editorial_year(slug):
    return XMAS_YEAR if slug == "christmas-gifts" else YEAR


def guide_page(g, items, counts):
    slug, group, label, _, title, intro = g
    path = f"/gifts/{slug}"
    h1_word = title.split(" ", 1)
    h1 = f"{e(h1_word[0])} <em>{e(h1_word[1])}</em>" if len(h1_word) == 2 else e(title)
    bands = [(0, 25, "Under $25"), (26, 50, "$25 to $50"), (51, 100, "$50 to $100"), (101, 99999, "Over $100")]
    rail = ['<button class="rf on" data-min="0" data-max="99999" aria-pressed="true">All prices</button>']
    if group != "budget":
        for lo, hi, lab in bands:
            if any(lo <= p["price"] <= hi for p in items):
                rail.append(f'<button class="rf" data-min="{lo}" data-max="{hi}" aria-pressed="false">{lab}</button>')
    related = [x for x in GUIDES if x[0] != slug and (x[1] == group or x[1] == "budget")][:10]
    rel = "".join(f'<a class="pill" href="/gifts/{x[0]}">{e(x[4])}<small>{counts[x[0]]}</small></a>' for x in related)
    lo = min(p["price"] for p in items)
    hi = max(p["price"] for p in items)
    span = price_span(lo, hi)
    if slug in DESC_OVERRIDES:
        desc = DESC_OVERRIDES[slug].format(n=len(items), span=span)
    else:
        desc = f"{len(items)} hand-picked {title.lower()} for {YEAR}, {span}. {intro}"[:300]
    body = f"""<header class="phead">
  <div class="kicker">Gift guide &middot; {len(items)} ideas</div>
  <h1>{h1}</h1>
  <p class="sub">{e(intro)}</p>
  {disclosure()}
</header>
<main id="main">
<div class="wrap wide">
  {top_picks(slug)}
  {season_strip(slug)}
  <div class="ask rv"><p><b>Shopping for someone specific?</b> Describe them and Gifty's AI picks gifts in seconds.</p>
    <a class="btn btn-fill" href="/#finder">Ask Gifty &rarr;</a></div>
  {'<div class="rail">' + ''.join(rail) + '</div>' if len(rail) > 2 else ''}
  <div class="ggrid">
{chr(10).join(card(p) for p in items)}
  </div>
  <p class="note">Price bands are a rough guide; Amazon shows today's price. Links are affiliate links.</p>
  <h2 class="sec-t">More gift guides</h2>
  <div class="related">{rel}<a class="pill" href="/gifts/">All gift guides</a></div>
</div>
</main>"""
    ld = {
        "@context": "https://schema.org", "@type": "ItemList", "name": title,
        "url": SITE + path, "numberOfItems": len(items),
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": p["name"]}
                            for i, p in enumerate(items)],
    }
    return page(f"{title} ({YEAR}): {len(items)} Ideas They'll Love — Gifty", desc, path, body, now=True, jsonld=ld)


def editorial_page(ed):
    slug, title, h1, intro, sections = ed
    path = f"/gifts/{slug}"
    year = editorial_year(slug)
    byname = {p["name"]: p for p in PRODUCTS}
    blocks, allp = [], []
    for sec, blurb, names in sections:
        missing = [n for n in names if n not in byname]
        if missing:
            sys.exit(f"{slug}: unknown products {missing}")
        items = [byname[n] for n in names]
        allp += items
        blocks.append(f'<h2 class="sec-t">{e(sec)}</h2>\n<p class="sub" style="color:var(--cream-45);margin:-6px 0 20px">{e(blurb)}</p>\n'
                      f'<div class="ggrid">\n{chr(10).join(card(p) for p in items)}\n</div>')
    toc = "".join(f'<a class="pill" href="#s{i}">{e(s[0])}</a>' for i, s in enumerate(sections))
    blocks = [b.replace('<h2 class="sec-t">', f'<h2 class="sec-t" id="s{i}">', 1) for i, b in enumerate(blocks)]
    others = "".join(f'<a class="pill" href="/gifts/{x[0]}">{e(x[4])}</a>' for x in GUIDES
                     if x[0] in ("for-her", "for-him", "for-kids", "for-teens", "under-25", "under-50", "luxury-gifts"))
    body = f"""<header class="phead">
  <div class="kicker">{year} gift guide &middot; {len(allp)} ideas</div>
  <h1>{h1}</h1>
  <p class="sub">{e(intro)}</p>
  {disclosure()}
</header>
<main id="main">
<div class="wrap wide">
  <div class="ask rv"><p><b>Still stuck on someone?</b> Describe them and Gifty's AI picks gifts in seconds.</p>
    <a class="btn btn-fill" href="/#finder">Ask Gifty &rarr;</a></div>
  <div class="related">{toc}</div>
  {chr(10).join(blocks)}
  <p class="note">Price bands are a rough guide; Amazon shows today's price and delivery dates. Links are affiliate links.</p>
  <h2 class="sec-t">More gift guides</h2>
  <div class="related">{others}<a class="pill" href="/gifts/">All gift guides</a></div>
</div>
</main>"""
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": f"{title} {year}",
          "url": SITE + path, "numberOfItems": len(allp),
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": p["name"]} for i, p in enumerate(allp)]}
    desc = f"The {year} {title.lower()}: {len(allp)} hand-picked gifts for her, him, parents, kids and teens, plus stocking stuffers under $25."
    return page(f"{title} {year}: {len(allp)} Gifts Worth Unwrapping — Gifty", desc, path, body, now=True, jsonld=ld)


def hub_page(counts):
    secs = []
    for key, name in GROUPS:
        tiles = []
        for g in GUIDES:
            if g[1] != key:
                continue
            sample = next(p for p in PRODUCTS if g[3](p))
            ic = {"budget": "gift", "occasion": "gift"}.get(key) or ("kids" if g[0] == "for-kids" else kind(sample))
            if key == "person":
                ic = "gift" if g[0] != "for-kids" else "kids"
            tiles.append(f'<a class="hub rv" href="/gifts/{g[0]}">{icon(ic, 30)}<span>{e(g[4])}'
                         f'<small>{counts[g[0]]} ideas</small></span></a>')
        secs.append(f'<h2 class="sec-t">{name}</h2>\n<div class="hubgrid">{"".join(tiles)}</div>')
    body = f"""<header class="phead">
  <div class="kicker">Gift ideas &middot; {len(PRODUCTS)} hand-picked products</div>
  <h1>Every kind of gift, <em>sorted.</em></h1>
  <p class="sub">Browse by person, interest, budget or occasion — or describe someone to Gifty's AI and get ideas made just for them.</p>
</header>
<main id="main">
<div class="wrap wide">
  <div class="ask rv"><p><b>Not sure where to start?</b> Tell Gifty about them in one sentence.</p>
    <a class="btn btn-fill" href="/#finder">Ask Gifty &rarr;</a></div>
  <h2 class="sec-t">Seasonal</h2>
  <div class="hubgrid">{"".join(f'<a class="hub rv" href="/gifts/{x[0]}">{icon("gift", 30)}<span>{e(x[1])} {editorial_year(x[0])}<small>{sum(len(s[2]) for s in x[4])} ideas</small></span></a>' for x in EDITORIALS)}</div>
  {chr(10).join(secs)}
</div>
</main>"""
    return page(f"Gift Ideas for Everyone ({YEAR}) — Gifty",
                f"{len(PRODUCTS)} hand-picked gift ideas sorted by person, interest, budget and occasion. Or ask Gifty's AI for ideas made for one specific person.",
                "/gifts/", body, now=True)


def homepage():
    rows = []
    for name, badge in HOMEPAGE_PICKS:
        p = next((x for x in PRODUCTS if x["name"] == name), None)
        if not p:
            sys.exit(f"HOMEPAGE_PICKS: no product named {name!r}")
        tags = set(p["tags"])
        f = ["all"]
        if p["price"] <= 50: f.append("under50")
        if p["price"] >= 100: f.append("luxury")
        if tags & {"her", "mom"}: f.append("her")
        if tags & {"him", "dad"}: f.append("him")
        k = kind(p)
        rows.append({"i": icon(k, 64), "tag": badge, "cat": LABELS.get(k, "Gift"), "nm": p["name"],
                     "ds": p["why"], "pr": band(p["price"]), "t": f, "u": link(p)})
    idx = PUBLIC / "index.html"
    src = idx.read_text()
    # Same markup renderProd() writes, so crawlers and no-JS visitors see the picks too;
    # the script replaces it on load (no "rv" here, so nothing starts hidden).
    tag = lambda r: '<span class="card-tag">' + e(r["tag"]) + "</span>" if r["tag"] else ""
    cards = "".join(
        f'\n<a class="card" target="_blank" rel="sponsored nofollow noopener" href="{e(r["u"])}">'
        f'<div class="card-top">{tag(r)}{r["i"]}</div>'
        f'<div class="card-bd"><div class="card-cat">{e(r["cat"])}</div><div class="card-nm">{e(r["nm"])}</div>'
        f'<div class="card-ds">{e(r["ds"])}</div><div class="card-ft"><div class="card-pr">{e(r["pr"])}</div>'
        f'<div class="card-go">{CTA} &rarr;</div></div></div></a>' for r in rows)
    src, n = re.subn(r"<!-- PGRID:START.*?<!-- PGRID:END -->",
                     lambda _: "<!-- PGRID:START (generated by scripts/build_catalog.py) -->" + cards + "\n<!-- PGRID:END -->",
                     src, flags=re.S)
    if n != 1:
        sys.exit("index.html: PGRID:START/PGRID:END markers not found")
    strip = "".join(f'<a class="rf" href="{e(u)}">{e(t)}</a>' for u, t in SEASON["links"])
    src, n = re.subn(r"<!-- SEASON:START.*?<!-- SEASON:END -->",
                     lambda _: ("<!-- SEASON:START (generated by scripts/build_catalog.py from SEASON) -->\n"
                                f'<div class="rail season-strip" role="navigation" aria-label="{e(SEASON["title"])}">'
                                f'<span class="season-t">{e(SEASON["title"])}</span>{strip}</div>\n<!-- SEASON:END -->'),
                     src, flags=re.S)
    if n != 1:
        sys.exit("index.html: SEASON:START/SEASON:END markers not found")
    src = re.sub(r"catalogue of \d+ hand-picked products", f"catalogue of {len(PRODUCTS)} hand-picked products", src)
    src = re.sub(r"Browse \d+\+? hand-picked gifts", f"Browse {len(PRODUCTS)} hand-picked gifts", src)
    src = faq_ld(src)
    new, n = re.subn(r"/\* PROD:START.*?/\* PROD:END \*/",
                     lambda _: "/* PROD:START — generated by scripts/build_catalog.py */\nconst PROD="
                     + json.dumps(rows, ensure_ascii=False, indent=0).replace("</", "<\\/") + ";\n/* PROD:END */",
                     src, flags=re.S)
    if n != 1:
        sys.exit("index.html: PROD:START/PROD:END markers not found")
    idx.write_text(new)


def faq_entities(src, name="index.html"):
    """FAQPage JSON-LD dict built from the visible FAQ (<details> between FAQ markers), or None if the page has none."""
    m = re.search(r"<!-- FAQ:START -->(.*?)<!-- FAQ:END -->", src, re.S)
    if not m:
        return None
    text = lambda h: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip()
    qa = re.findall(r"<summary>(.*?)</summary>\s*<p>(.*?)</p>", m.group(1), re.S)
    if not qa:
        sys.exit(f"{name}: FAQ markers found but no <details><summary>…</summary><p>…</p> items")
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": text(q), "acceptedAnswer": {"@type": "Answer", "text": text(a)}} for q, a in qa]}


def faq_ld(src):
    """FAQPage JSON-LD built from the visible FAQ (<details> between FAQ markers), so they never drift."""
    ld = faq_entities(src)
    if not ld:
        sys.exit("index.html: FAQ:START/FAQ:END markers not found")
    block = ("<!-- FAQLD:START (generated by scripts/build_catalog.py from the FAQ section, do not edit) -->\n"
             f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n<!-- FAQLD:END -->')
    src, n = re.subn(r"<!-- FAQLD:START.*?<!-- FAQLD:END -->", lambda _: block, src, flags=re.S)
    if n != 1:
        sys.exit("index.html: FAQLD:START/FAQLD:END markers not found")
    return src


def not_found_page():
    """public/404.html: Cloudflare Pages serves it with status 404 for unknown paths
    (without it, Pages treats the site as a single-page app and answers every path with index.html + 200)."""
    tiles = "".join(f'<a class="hub" href="/gifts/{slug}">{icon("gift", 30)}<span>{e(label)}</span></a>'
                    for slug, label in FOOTER_GUIDES[:6])
    body = f"""<header class="phead">
  <div class="kicker">Error 404 &middot; Page not found</div>
  <h1>This page has <em>wandered off.</em></h1>
  <p class="sub">The link may be old or mistyped. Start again from the homepage, browse a gift guide,
    or describe the person and let Gifty's AI find ideas for them.</p>
  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:28px">
    <a class="btn btn-fill" href="/">Go to the homepage &rarr;</a>
    <a class="btn btn-out" href="/gifts/">Browse all gift guides</a>
  </div>
</header>
<main id="main">
<div class="wrap wide">
  <h2 class="sec-t" style="margin-top:0">Popular gift guides</h2>
  <div class="hubgrid">{tiles}</div>
</div>
</main>"""
    src = page("Page not found — Gifty", "This page does not exist. Find gift ideas on Gifty instead.", "/404", body)
    src = src.replace(ADSENSE + "\n", "")
    src = re.sub(r'<link rel="canonical"[^>]*>', '<meta name="robots" content="noindex">', src)
    src = re.sub(r'<meta property="og:[^>]*>\n', "", src)
    return src


def top_picks_posts():
    """Journal posts with <!-- TOPPICKS:START/END --> markers get the disclosure + 'Our top picks' box
    from TOP_PICKS, the box CSS in <head>, and product links (/dp/ASIN) for those picks in the text."""
    changed = 0
    for f in sorted(PUBLIC.glob("blog-*.html")):
        s = f.read_text()
        if "<!-- TOPPICKS:START" not in s:
            continue
        if f.stem not in TOP_PICKS:
            sys.exit(f"{f.name}: has TOPPICKS markers but no TOP_PICKS entry")
        block = ("<!-- TOPPICKS:START (generated by scripts/build_catalog.py from TOP_PICKS, do not edit) -->\n"
                 f'<div class="tp-wrap">{disclosure()}\n{top_picks(f.stem)}</div>\n<!-- TOPPICKS:END -->')
        new = re.sub(r"<!-- TOPPICKS:START.*?<!-- TOPPICKS:END -->", lambda _: block, s, flags=re.S)
        css = f"<style>/* TOPPICKS-CSS */{TOPPICKS_CSS}.tp-wrap .aff{{margin:0 0 14px}}</style>"
        if "/* TOPPICKS-CSS */" in new:  # refresh the copy so CSS edits reach the posts
            new = re.sub(r"<style>/\* TOPPICKS-CSS \*/.*?</style>", lambda _: css, new, count=1, flags=re.S)
        else:
            new = new.replace("</head>", css + "\n</head>", 1)
        byname = {p["name"]: p for p in PRODUCTS}
        for n in TOP_PICKS[f.stem]:
            p = byname[n]
            if p["asin"]:
                new = re.sub(r'href="https://www\.amazon\.com/s\?k=[^"]*"(?=[^>]*>\s*<strong>' + re.escape(e(n)) + "</strong>)",
                             f'href="{e(link(p))}"', new)
        if new != s:
            f.write_text(new)
            changed += 1
    return changed


def check_disclosure():
    """Every Journal post needs the Amazon disclosure above its first Amazon link."""
    bad = []
    for f in sorted(PUBLIC.glob("blog-*.html")):
        s = f.read_text()
        body = s[s.find("<body"):]
        d, a = body.find(DISCLOSURE), body.find("amazon.com/")
        if d == -1 or (a != -1 and a < d):
            bad.append(f.name)
    return bad


def ensure_adsense():
    """Put the AdSense Auto ads script in every page that lacks it (hand-written pages, new Journal posts)."""
    changed = 0
    for f in sorted(PUBLIC.rglob("*.html")):
        s = f.read_text()
        if "adsbygoogle.js" in s or "</head>" not in s or f.name == "404.html":
            continue
        c = re.search(r'<link rel="canonical" href="[^"]*">', s)
        new = s.replace(c.group(0), c.group(0) + "\n" + ADSENSE, 1) if c else s.replace("</head>", ADSENSE + "\n</head>", 1)
        f.write_text(new)
        changed += 1
    return changed


def ensure_icons():
    """Put the favicon links in every page that lacks them (hand-written pages, new Journal posts)."""
    changed = 0
    for f in sorted(PUBLIC.rglob("*.html")):
        s = f.read_text()
        if 'href="/favicon.ico"' in s or "</head>" not in s:
            continue
        s = re.sub(r'<link\b[^>]*\brel="(?:icon|shortcut icon|apple-touch-icon|manifest)"[^>]*>\s*', "", s)
        c = re.search(r'<link rel="canonical" href="[^"]*">', s)
        new = s.replace(c.group(0), c.group(0) + "\n" + FAVICON_LINKS, 1) if c else s.replace("</head>", FAVICON_LINKS + "\n</head>", 1)
        f.write_text(new)
        changed += 1
    return changed


PINTEREST_VERIFY = '<meta name="p:domain_verify" content="f4ac93080a886be5104c450d3cd89f7f"/>'


def ensure_pinterest_verify():
    """Pinterest website claim (AIL-413, account pinterest.com/askgifty) in every page's head."""
    changed = 0
    for f in sorted(PUBLIC.rglob("*.html")):
        s = f.read_text()
        if "p:domain_verify" in s or "</head>" not in s or f.name == "404.html":
            continue
        f.write_text(s.replace("</head>", PINTEREST_VERIFY + "\n</head>", 1))
        changed += 1
    return changed


NOSCRIPT_RV = "<noscript><style>.rv{opacity:1;transform:none}</style></noscript>"


def ensure_noscript():
    """Pages with scroll-reveal (.rv) start hidden; show them when JS is off (index.html has its own rule)."""
    changed = 0
    for f in sorted(PUBLIC.rglob("*.html")):
        s = f.read_text()
        if ".rv{opacity:1" in s or "</head>" not in s or not re.search(r'class="[^"]*\brv\b', s):
            continue
        f.write_text(s.replace("</head>", NOSCRIPT_RV + "\n</head>", 1))
        changed += 1
    return changed


def llms_txt():
    """public/llms.txt: what the site is and its main pages, for AI assistants (llmstxt.org)."""
    def title_of(f):
        t = re.search(r"<title>(.*?)</title>", f.read_text(), re.S)
        return re.sub(r"\s+[—–|-]\s+Gifty$", "", html.unescape(t.group(1)).strip()) if t else f.stem
    lines = [
        "# Gifty (askgifty.com)", "",
        f"> Gifty is a free AI gift finder. Describe the person you are shopping for (hobbies, occasion, budget) "
        f"and it suggests four real gifts with a price band and an Amazon link for each. No account needed. "
        f"Every idea comes from a hand-picked catalogue of {len(PRODUCTS)} products, also browsable as gift guides.", "",
        "- Made by Nodari Khomeriki (https://www.khomeriki.design/).",
        "- Gifts show a price band (" + ", ".join(label for _, label in BANDS) + "), not a price; "
        "links are Amazon affiliate links (tag " + AMZ_TAG + ").",
        "- The AI gift finder is at https://askgifty.com/ (search box in the hero); the API is POST /api/gift {\"q\": \"...\"}.", "",
        "## Gift guides", "",
        f"- [All gift guides]({SITE}/gifts/): every guide by person, interest, budget and occasion",
    ]
    for ed in EDITORIALS:
        lines.append(f"- [{ed[1]} {editorial_year(ed[0])}]({SITE}/gifts/{ed[0]})")
    for g in GUIDES:
        lines.append(f"- [{g[4]}]({SITE}/gifts/{g[0]}): {g[5]}")
    lines += ["", "## Journal", "", f"- [Journal]({SITE}/blog): gift-giving articles"]
    for f in sorted(PUBLIC.glob("blog-*.html")):
        if re.fullmatch(r"blog-post-\d+", f.stem):
            continue
        lines.append(f"- [{title_of(f)}]({SITE}/{f.stem})")
    lines += ["", "## About", "",
              f"- [About]({SITE}/about)", f"- [Affiliate disclosure]({SITE}/affiliate)",
              f"- [Privacy]({SITE}/privacy)", f"- [Contact]({SITE}/contact)", ""]
    (PUBLIC / "llms.txt").write_text("\n".join(lines))
    return len(lines)


def lastmod(f):
    """Date of the file's last commit; today if it has uncommitted changes or is new."""
    import subprocess, datetime
    today = datetime.date.today().isoformat()
    try:
        dirty = subprocess.run(["git", "status", "--porcelain", "--", str(f)], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        if dirty:
            return today
        d = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(f)], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        return d or today
    except OSError:
        return today


def sitemap():
    urls = []
    for f in sorted(PUBLIC.rglob("*.html")):
        rel = f.relative_to(PUBLIC).as_posix()[:-5]
        if rel == "404":
            continue  # error page, noindex
        if rel == "index":
            path, pri = "/", "1.0"
        elif rel.endswith("/index"):
            path, pri = "/" + rel[:-6] + "/", "0.9"
        else:
            path = "/" + rel
            pri = "0.8" if rel.startswith("gifts/") else ("0.6" if rel.startswith("blog") else "0.3")
        urls.append(f"  <url><loc>{SITE}{path}</loc><lastmod>{lastmod(f)}</lastmod><priority>{pri}</priority></url>")
    (PUBLIC / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                        + "\n".join(urls) + "\n</urlset>\n")
    return len(urls)


BLOGMETA_RE = re.compile(r"\n?<!-- BLOGMETA:START.*?<!-- BLOGMETA:END -->", re.S)


def first_commit(f):
    """Date the file was first committed; today if it is not in git yet."""
    import subprocess, datetime
    try:
        out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cs", "--", str(f)],
                             capture_output=True, text=True, cwd=ROOT).stdout.split()
        return out[-1] if out else datetime.date.today().isoformat()
    except OSError:
        return datetime.date.today().isoformat()


def blog_meta():
    """Share tags + BlogPosting JSON-LD for every Journal post (public/blog-*.html).

    Written between BLOGMETA markers right after the canonical, from the page's own
    <title>, description and canonical, so a post copied from blog-post-3.html gets
    its own block on the next build. Files whose block is already current are left alone.
    """
    changed = 0
    for f in sorted(PUBLIC.glob("blog-*.html")):
        s = f.read_text()
        t = re.search(r"<title>(.*?)</title>", s, re.S)
        d = re.search(r'<meta name="description" content="([^"]*)"', s)
        c = re.search(r'<link rel="canonical" href="([^"]*)">', s)
        if not (t and d and c):
            sys.exit(f"{f.name}: needs <title>, meta description and canonical")
        title = html.unescape(t.group(1)).strip()
        title = re.sub(r"\s+[—–-]\s+Gifty$", "", title)
        desc = html.unescape(d.group(1)).strip()
        url = c.group(1)
        body = BLOGMETA_RE.sub("", s)
        faq = faq_entities(body, f.name)  # visible FAQ section (optional) -> FAQPage JSON-LD
        ld = {
            "@context": "https://schema.org", "@type": "BlogPosting",
            "headline": title, "description": desc, "url": url,
            "mainEntityOfPage": url, "image": f"{SITE}/hero-poster.jpg",
            "datePublished": first_commit(f), "dateModified": lastmod(f),
            "inLanguage": "en",
            "author": {"@type": "Organization", "name": "Gifty", "url": f"{SITE}/"},
            "publisher": {"@type": "Organization", "name": "Gifty", "url": f"{SITE}/"},
        }
        crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Gifty", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Journal", "item": f"{SITE}/blog"},
            {"@type": "ListItem", "position": 3, "name": title, "item": url}]}
        js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
        block = ("\n<!-- BLOGMETA:START (generated by scripts/build_catalog.py, do not edit) -->\n"
                 '<meta property="og:type" content="article">\n'
                 '<meta property="og:site_name" content="Gifty">\n'
                 f'<meta property="og:title" content="{e(title)}">\n'
                 f'<meta property="og:description" content="{e(desc)}">\n'
                 f'<meta property="og:url" content="{e(url)}">\n'
                 f'<meta property="og:image" content="{SITE}/hero-poster.jpg">\n'
                 '<meta name="twitter:card" content="summary_large_image">\n'
                 f'<script type="application/ld+json">{js(ld)}</script>\n'
                 f'<script type="application/ld+json">{js(crumbs)}</script>\n'
                 + (f'<script type="application/ld+json">{js(faq)}</script>\n' if faq else "")
                 + "<!-- BLOGMETA:END -->")
        anchor = c.group(0)
        new = body.replace(anchor, anchor + block, 1)
        if new != s:
            f.write_text(new)
            changed += 1
    return changed


def main():
    out = PUBLIC / "gifts"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.html"):
        old.unlink()
    counts = {}
    for g in GUIDES:
        items = sorted((p for p in PRODUCTS if g[3](p)), key=lambda p: (p["price"], p["name"]))
        if len(items) < 6:
            sys.exit(f"guide {g[0]} has only {len(items)} products")
        counts[g[0]] = len(items)
    for g in GUIDES:
        items = sorted((p for p in PRODUCTS if g[3](p)), key=lambda p: (p["price"], p["name"]))
        (out / f"{g[0]}.html").write_text(guide_page(g, items, counts))
    for ed in EDITORIALS:
        (out / f"{ed[0]}.html").write_text(editorial_page(ed))
    (out / "index.html").write_text(hub_page(counts))
    (PUBLIC / "404.html").write_text(not_found_page())
    (PUBLIC / "data").mkdir(exist_ok=True)
    (PUBLIC / "data" / "products.json").write_text(json.dumps(
        [{**{k: v for k, v in p.items() if k != "asin" or v}, "url": link(p)} for p in PRODUCTS],
        ensure_ascii=False, indent=1))
    (ROOT / "lib").mkdir(exist_ok=True)
    compact = [[i, p["name"], p["price"], p["q"], " ".join(p["tags"]), p["why"]] + ([p["asin"]] if p["asin"] else [])
               for i, p in enumerate(PRODUCTS)]
    (ROOT / "lib" / "catalog.js").write_text(
        "// GENERATED by scripts/build_catalog.py from data/products.py — do not edit.\n"
        "// [id, name, approx USD price, Amazon search query, tags, why, ASIN (optional)]\n"
        "export default " + json.dumps(compact, ensure_ascii=False) + ";\n")
    homepage()
    tp = top_picks_posts()
    if tp:
        print(f"top picks box updated in {tp} post(s)")
    a = ensure_adsense()
    if a:
        print(f"AdSense script added to {a} page(s)")
    ic = ensure_icons()
    if ic:
        print(f"favicon links added to {ic} page(s)")
    pv = ensure_pinterest_verify()
    if pv:
        print(f"Pinterest domain verify tag added to {pv} page(s)")
    ns = ensure_noscript()
    if ns:
        print(f"noscript reveal rule added to {ns} page(s)")
    llms_txt()
    b = blog_meta()
    if b:
        print(f"blog meta updated in {b} post(s)")
    n = sitemap()
    missing = check_disclosure()
    if missing:
        print("WARNING: no Amazon disclosure above the first Amazon link in: " + ", ".join(missing))
    print(f"{len(PRODUCTS)} products, {len(GUIDES)} guides, sitemap {n} urls")
    for g in GUIDES:
        print(f"  /gifts/{g[0]:<22} {counts[g[0]]}")


if __name__ == "__main__":
    main()
