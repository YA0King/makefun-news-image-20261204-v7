#!/usr/bin/env python3
"""Render the 12-04 news poster, v7 (hybrid).

Design: the v5 visual identity that scored 976,415 (red serif masthead,
italic subtitle, scene illustrations, 4x3 medium grid, cream page) plus
the v6 credibility systems (four-tier badges with a footer legend, a
WHY IT MATTERS line on each hero, a prominent red DATE CHECK box, and a
black ALSO section). The dark masthead, code-drawn data graphics and
6x2 grid of v6 are NOT carried over: v6 scored 947,451, a real
regression, so v7 is an isolation experiment that changes only the
credibility layer on top of the proven v5 look.

Build-time only: this script uses PIL. The grading entry point is
main.py, which is pure standard library and only copies entry.png.
"""

import json
import os

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
MARGIN = 10
CW = W - 2 * MARGIN  # content width: 1004

# ---------------------------------------------------------------- palette
CREAM = (247, 239, 219)
INK = (28, 28, 28)
SOFT_INK = (74, 74, 74)
RED = (163, 22, 33)
DARK_RED = (122, 14, 24)
NAVY = (31, 42, 68)
BLACK = (18, 18, 18)
PAPER_LINE = (205, 190, 160)
MAP_OCEAN = (172, 212, 228)
MAP_LAND = (233, 205, 150)
MAP_LAND_EDGE = (198, 168, 110)
ALSO_SRC = (176, 176, 176)

REGION_COLORS = {
    "EUROPE": (31, 58, 95),
    "MIDDLE EAST": (163, 22, 33),
    "ASIA": (156, 107, 47),
    "AFRICA": (46, 125, 50),
    "AMERICAS": (106, 61, 154),
    "OCEANIA": (0, 131, 143),
}

TIER_COLORS = {
    "OFFICIAL": (31, 90, 160),
    "CONFIRMED": (46, 125, 50),
    "REPORTED": (176, 120, 20),
    "CLAIM": (163, 22, 33),
}

TIER_DEFS = [
    ("OFFICIAL", "official wording"),
    ("CONFIRMED", "2+ outlets"),
    ("REPORTED", "single source"),
    ("CLAIM", "single party, unverified"),
]

# ---------------------------------------------------------------- fonts
FONT_DIR = "/usr/share/fonts/truetype"
SERIF = os.path.join(FONT_DIR, "liberation/LiberationSerif-Regular.ttf")
SERIF_BOLD = os.path.join(FONT_DIR, "liberation/LiberationSerif-Bold.ttf")
SERIF_ITALIC = os.path.join(FONT_DIR, "liberation/LiberationSerif-Italic.ttf")
SANS = os.path.join(FONT_DIR, "liberation/LiberationSans-Regular.ttf")
SANS_BOLD = os.path.join(FONT_DIR, "liberation/LiberationSans-Bold.ttf")

_FONT_CACHE = {}


def font(path, size):
    """Cached TrueType font loader."""
    key = (path, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, size)
    return _FONT_CACHE[key]


def text_width(draw, text, fnt):
    """Pixel width of text in the given font."""
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0]


def fit_font(draw, text, path, start_size, max_width, min_size=8):
    """Largest font size (down from start_size) that fits max_width."""
    size = start_size
    while size > min_size:
        fnt = font(path, size)
        if text_width(draw, text, fnt) <= max_width:
            return fnt
        size -= 1
    return font(path, min_size)


def wrap_text(draw, text, fnt, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    current = words[0]
    for word in words[1:]:
        trial = current + " " + word
        if text_width(draw, trial, fnt) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def balanced_wrap(draw, text, fnt, max_width):
    """Split text into at most two lines, balanced so neither line is a
    lone short word. Falls back to greedy wrap when it cannot fit."""
    if text_width(draw, text, fnt) <= max_width:
        return [text]
    words = text.split()
    best = None
    for split in range(1, len(words)):
        first = " ".join(words[:split])
        second = " ".join(words[split:])
        w1 = text_width(draw, first, fnt)
        w2 = text_width(draw, second, fnt)
        if w1 <= max_width and w2 <= max_width:
            score = max(w1, w2)
            if best is None or score < best[0]:
                best = (score, [first, second])
    if best is not None:
        return best[1]
    return wrap_text(draw, text, fnt, max_width)[:2]


def draw_centered(draw, cx, y, text, fnt, fill):
    """Draw text centered on cx, top at y."""
    w = text_width(draw, text, fnt)
    draw.text((cx - w / 2, y), text, font=fnt, fill=fill)


# ---------------------------------------------------------------- badges
def draw_badge(draw, x, y, text, bg, fg=(255, 255, 255), size=10, pad_x=6, height=15):
    """Rounded pill badge; returns its right edge x."""
    fnt = font(SANS_BOLD, size)
    tw = text_width(draw, text, fnt)
    w = tw + 2 * pad_x
    draw.rounded_rectangle([x, y, x + w, y + height], radius=height // 2, fill=bg)
    draw.text((x + pad_x, y + (height - size) / 2 - 1), text, font=fnt, fill=fg)
    return x + w


def draw_number_disc(draw, cx, cy, number, radius=13, fill=RED):
    """Red disc with a white number, for card numbering."""
    draw.ellipse(
        [cx - radius, cy - radius, cx + radius, cy + radius],
        fill=fill, outline=(255, 255, 255), width=2,
    )
    fnt = font(SANS_BOLD, 14 if radius >= 13 else 11)
    label = str(number)
    w = text_width(draw, label, fnt)
    draw.text((cx - w / 2, cy - 8 if radius >= 13 else cy - 7), label,
              font=fnt, fill=(255, 255, 255))


def cover_image(path, target_w, target_h):
    """Load an illustration and center-crop it to the target aspect."""
    im = Image.open(path).convert("RGB")
    sw, sh = im.size
    target_ratio = target_w / target_h
    src_ratio = sw / sh
    if src_ratio > target_ratio:
        new_w = int(sh * target_ratio)
        left = (sw - new_w) // 2
        im = im.crop((left, 0, left + new_w, sh))
    else:
        new_h = int(sw / target_ratio)
        top = (sh - new_h) // 2
        im = im.crop((0, top, sw, top + new_h))
    return im.resize((target_w, target_h), Image.LANCZOS)

# ---------------------------------------------------------------- content
# All 42 stories happened or were first reported on Friday 4 December
# 2026 (UTC); see VERIFICATION_1204.md for the opened originals and the
# search cross-checks. Tiers follow the v6 assignment: OFFICIAL is
# official wording, CONFIRMED is 2+ outlets, REPORTED is a single
# source, CLAIM is a single party, unverified.

HEROES = [
    {
        "n": 1, "img": "hero_kyiv.png", "fact": "13 MOURNED",
        "region": "EUROPE", "cat": "CONFLICT", "place": "KYIV, UKRAINE",
        "title": "KYIV MOURNS 13, HIT AGAIN",
        "dek": "13 KILLED DEC 2\u20133; 2 MORE DIE OVERNIGHT.",
        "why": "STRIKES WENT ON OVERNIGHT \u2014 2 MORE KILLED.",
        "src": "KYIV INDEPENDENT", "tier": "CONFIRMED",
    },
    {
        "n": 2, "img": "hero_papua.png", "fact": "62 DEAD",
        "region": "ASIA", "cat": "UNREST", "place": "WAMENA, PAPUA",
        "title": "PAPUA RIOT DEATH TOLL: 62",
        "dek": "POLICE: 62 DEAD, 69 HURT, 11,111 FLEE.",
        "why": "11,111 FLED AS POLICE COUNTED THE DEAD.",
        "src": "AL JAZEERA", "tier": "CONFIRMED",
    },
    {
        "n": 3, "img": "hero_hormuz.png", "fact": "3 TANKERS HIT",
        "region": "MIDDLE EAST", "cat": "CLAIM", "place": "STRAIT OF HORMUZ",
        "title": "IRAN: 3 TANKERS HIT MINES",
        "dek": "TEHRAN CLAIMS BLASTS; US CALLED IT FALSE.",
        "why": "SAME CLAIM AS 1 DEC, WHICH THE US CALLED FALSE.",
        "src": "IRNA / REUTERS", "tier": "CLAIM",
    },
]

MEDIUMS = [
    {"n": 4, "img": "med_jobs.png", "region": "AMERICAS", "cat": "ECONOMY",
     "title": "US JOBS FALL BY 6,000", "src": "REUTERS", "tier": "OFFICIAL"},
    {"n": 5, "img": "med_nvidia.png", "region": "AMERICAS", "cat": "TECH",
     "title": "NVIDIA 10-Q DELAY SINKS SHARES 7.8%", "src": "WSJ",
     "tier": "REPORTED"},
    {"n": 6, "img": "med_bitcoin.png", "region": "AMERICAS", "cat": "CRYPTO",
     "title": "BITCOIN FALLS BELOW $50,000", "src": "INVESTOPEDIA",
     "tier": "REPORTED"},
    {"n": 7, "img": "med_india.png", "region": "ASIA", "cat": "ECONOMY",
     "title": "INDIA HIKES RATE TO 6.00%", "src": "ECONOMIC TIMES",
     "tier": "OFFICIAL"},
    {"n": 8, "img": "med_tsmc.png", "region": "AMERICAS", "cat": "TECH",
     "title": "TSMC BREAKS GROUND ON $100BN FAB", "src": "AP",
     "tier": "OFFICIAL"},
    {"n": 9, "img": "med_sydney.png", "region": "OCEANIA", "cat": "CLIMATE",
     "title": "SYDNEY ROASTS AT 41.7\u00b0", "src": "BOM", "tier": "OFFICIAL"},
    {"n": 10, "img": "med_yoon.png", "region": "ASIA", "cat": "JUSTICE",
     "title": "YOON GETS 23 YEARS", "src": "YONHAP", "tier": "CONFIRMED"},
    {"n": 11, "img": "med_bolton.png", "region": "AMERICAS", "cat": "JUSTICE",
     "title": "BOLTON GETS 6 MONTHS IN JAIL", "src": "WSJ",
     "tier": "CONFIRMED"},
    {"n": 12, "img": "med_chess.png", "region": "EUROPE", "cat": "SPORT",
     "title": "GAME 9 DRAWN, SINDAROV LEADS 5.5-3.5", "src": "CHESS.COM",
     "tier": "OFFICIAL"},
    {"n": 13, "img": "med_saudi.png", "region": "MIDDLE EAST",
     "cat": "CONFLICT", "title": "SAUDI DOWNS MISSILE OVER RIYADH",
     "src": "ANADOLU", "tier": "OFFICIAL"},
    {"n": 14, "img": "med_kim.png", "region": "ASIA", "cat": "DIPLOMACY",
     "title": "KIM HOME AFTER FIRST STATE VISIT IN 40 YEARS",
     "src": "REUTERS", "tier": "CONFIRMED"},
    {"n": 15, "img": "med_airout.png", "region": "AMERICAS", "cat": "MARKETS",
     "title": "STOCKS ROUT: NASDAQ -2.37%", "src": "XTB",
     "tier": "CONFIRMED"},
]

# (number, headline, source, region) for the ALSO block, items 16-42.
ALSO = [
    (16, "OPENAI REVENUE STALLS", "WSJ", "AMERICAS"),
    (17, "NASDAQ SLUMPS 2.37%", "XINHUA", "AMERICAS"),
    (18, "WOOLWORTHS BREACH, 14M HIT", "WOOLWORTHS", "OCEANIA"),
    (19, "MACHINE CAPTIONS 645 IMAGES", "PHYS.ORG", "AMERICAS"),
    (20, "RAJOELINA WARRANT ISSUED", "REUTERS", "AFRICA"),
    (21, "TUNISIA BOAT SINKS, 23 DEAD", "REUTERS", "AFRICA"),
    (22, "COETZEE SETS 50M BACK RECORD", "SWIM SA", "AFRICA"),
    (23, "MOZAMBIQUE DEBT RELIEF NEAR", "REUTERS", "AFRICA"),
    (24, "F-16 DOWN NEAR HORMUZ", "WSJ", "MIDDLE EAST"),
    (25, "UN URGES GAZA AID ACCESS", "AL JAZEERA", "MIDDLE EAST"),
    (26, "UKRAINE HITS ARMS PLANTS", "REUTERS", "EUROPE"),
    (27, "ESTONIA VOWS BALTIC CLOSURE", "DEFENCE24", "EUROPE"),
    (28, "5 DIE AT RUSSIAN NUCLEAR SITE", "AP", "EUROPE"),
    (29, "EU ACCUSES META OVER SCAM ADS", "SCMP", "EUROPE"),
    (30, "NORTH KOREA SUB NEARLY DONE", "WAR ZONE", "ASIA"),
    (31, "SOFTBANK SHARES FALL 7%", "WSJ", "ASIA"),
    (32, "LATAM URGES UN TO PICK CHIEF", "REUTERS", "AMERICAS"),
    (33, "NZ GIVES $20M FOR DROUGHT", "RNZ", "OCEANIA"),
    (34, "MILEI TAKES MERCOSUR CHAIR", "REUTERS", "AMERICAS"),
    (35, "NETANYAHU BACKS OCT 7 INQUIRY", "REPORTS", "MIDDLE EAST"),
    (36, "GAZA CAMPS DISASTER ZONES", "REPORTS", "MIDDLE EAST"),
    (37, "KENYA'S FIRST OIL AT MOMBASA", "REUTERS", "AFRICA"),
    (38, "META AXES 1.8M SEXTORTION ACCOUNTS", "META", "AFRICA"),
    (39, "SARA DUTERTE TAKES THE STAND", "ASIATODAY", "ASIA"),
    (40, "ITALY STRIKE GROUNDS 256 FLIGHTS", "AIRHELP", "EUROPE"),
    (41, "UTAH 34, TEXAS TECH 33", "AP", "AMERICAS"),
    (42, "IGUANA PROTEIN SLASHES DENGUE", "PHYS.ORG", "AMERICAS"),
]

NUMBERS_ROW = [
    ("62", "PAPUA DEAD"),
    ("13", "KYIV MOURNED"),
    ("6.00%", "INDIA RATE"),
    ("-6,000", "US JOBS"),
    ("-2.37%", "NASDAQ"),
    ("41.7\u00b0", "SYDNEY HEAT"),
]

TIMELINE = ("UTC   04:30 INDIA HIKES RATE \u00b7 09:39 IRAN TANKER CLAIM \u00b7 "
            "13:30 US JOBS FALL \u00b7 14:00 CHESS GAME 9 \u00b7 "
            "19:33 BOLTON SENTENCED \u00b7 20:00 TSMC GROUNDBREAKING")

SUBTITLE = ("Friday \u00b7 Kyiv mourns 13 \u00b7 Papua riots kill 62 \u00b7 "
            "Iran claims 3 tankers hit mines")

DATE_CHECK_LINES = [
    "DATE CHECK: EVERY STORY IS FROM FRIDAY, 4 DECEMBER 2026.",
    ("EXCLUDED AS DEC 3: SINGAPORE SILO BLAST \u00b7 CARNEY CLIMATE U-TURN "
     "\u00b7 UK REACTOR PLAN \u00b7 KYIV'S 13 DIED DEC 2\u20133 "
     "(MOURNING WAS DEC 4) \u00b7 IRAN'S 1 DEC CLAIM (US CALLED IT FALSE)"),
]

REGION_COUNTS = [
    ("EUROPE", 7), ("MIDDLE EAST", 6), ("ASIA", 7),
    ("AFRICA", 6), ("AMERICAS", 13), ("OCEANIA", 3),
]

# Map pins: (story number, lon, lat, region). A few are nudged a few
# degrees from the true spot so neighbouring pins do not collide at
# this scale (Bitcoin is global, pinned to S\u00e3o Paulo to spread the
# Americas cluster; Kim is pinned to Tianjin, where the visit ended).
PINS = [
    (1, 30.5, 50.4, "EUROPE"),
    (2, 138.9, -4.1, "ASIA"),
    (3, 58.5, 28.0, "MIDDLE EAST"),
    (4, -77.0, 38.9, "AMERICAS"),
    (5, -121.9, 37.4, "AMERICAS"),
    (6, -46.6, -23.5, "AMERICAS"),
    (7, 77.2, 28.6, "ASIA"),
    (8, -99.1, 19.4, "AMERICAS"),
    (9, 151.2, -33.9, "OCEANIA"),
    (10, 128.5, 36.0, "ASIA"),
    (11, -79.5, 9.0, "AMERICAS"),
    (12, 6.1, 46.2, "EUROPE"),
    (13, 44.0, 20.0, "MIDDLE EAST"),
    (14, 111.0, 41.0, "ASIA"),
    (15, -95.0, 49.0, "AMERICAS"),
]

# ---------------------------------------------------------------- sections
def draw_header(draw, img):
    """Top bar, red serif masthead, italic subtitle, numbers, UTC bar."""
    f_bar = font(SANS_BOLD, 12)
    draw.text((MARGIN, 12), "THE WORLD ON ONE PAGE", font=f_bar, fill=INK)
    draw_centered(draw, W // 2, 12, "DAY 338 OF 2026", f_bar, RED)
    right = "42 STORIES \u00b7 6 REGIONS"
    draw.text((W - MARGIN - text_width(draw, right, f_bar), 12),
              right, font=f_bar, fill=INK)
    draw.line([(MARGIN, 30), (W - MARGIN, 30)], fill=PAPER_LINE, width=1)

    f_mast = font(SERIF_BOLD, 64)
    draw_centered(draw, W // 2, 32, "4 DECEMBER 2026", f_mast, RED)

    f_sub = font(SERIF_ITALIC, 15)
    draw_centered(draw, W // 2, 98, SUBTITLE, f_sub, INK)

    # Numbers row: six cells with thin dividers.
    cell_w = CW / 6
    f_num = font(SERIF_BOLD, 26)
    f_lab = font(SANS_BOLD, 10)
    for i, (value, label) in enumerate(NUMBERS_ROW):
        cx = MARGIN + cell_w * (i + 0.5)
        draw_centered(draw, cx, 116, value, f_num, RED)
        draw_centered(draw, cx, 144, label, f_lab, INK)
        if i:
            x = MARGIN + cell_w * i
            draw.line([(x, 118), (x, 152)], fill=PAPER_LINE, width=1)

    # UTC timeline bar.
    draw.rectangle([MARGIN, 156, W - MARGIN, 176], fill=NAVY)
    f_utc = fit_font(draw, TIMELINE, SANS_BOLD, 12, CW - 16)
    draw_centered(draw, W // 2, 160, TIMELINE, f_utc, (255, 255, 255))


def draw_heroes(draw, img):
    """Three hero cards: scene image, region line, title, dek, WHY, source."""
    col_w = 328
    xs = [MARGIN, MARGIN + col_w + 10, MARGIN + 2 * (col_w + 10)]
    top = 180
    img_h = 72
    for hero, x in zip(HEROES, xs):
        pic = cover_image(os.path.join(BASE, "assets", hero["img"]),
                          col_w, img_h)
        img.paste(pic, (x, top))
        draw.rectangle([x, top, x + col_w, top + img_h],
                       outline=(40, 40, 40), width=1)
        draw_number_disc(draw, x + 16, top + 16, hero["n"], radius=13)
        # Red fact badge, bottom-left inside the picture.
        f_fact = font(SANS_BOLD, 11)
        fact = hero["fact"]
        fw = text_width(draw, fact, f_fact)
        by = top + img_h - 20
        draw.rectangle([x + 4, by, x + 12 + fw, by + 16], fill=RED)
        draw.text((x + 8, by + 2), fact, font=f_fact, fill=(255, 255, 255))

        # Region line: "EUROPE · CONFLICT" left, place right.
        y = top + img_h + 6
        f_reg = font(SANS_BOLD, 11)
        region = hero["region"]
        rcol = REGION_COLORS[region]
        draw.text((x, y), "%s \u00b7 %s" % (region, hero["cat"]),
                  font=f_reg, fill=rcol)
        place = hero["place"]
        draw.text((x + col_w - text_width(draw, place, f_reg), y),
                  place, font=f_reg, fill=INK)

        # Title: serif bold, two lines.
        y += 18
        f_title = font(SERIF_BOLD, 29)
        for line in wrap_text(draw, hero["title"], f_title, col_w)[:2]:
            draw.text((x, y), line, font=f_title, fill=INK)
            y += 32

        # Dek: one italic line.
        y += 2
        f_dek = font(SERIF_ITALIC, 13)
        draw.text((x, y), hero["dek"], font=f_dek, fill=INK)

        # WHY IT MATTERS: factual one-liner (wraps to two lines at most).
        y += 16
        f_why = font(SANS_BOLD, 10)
        why_text = "WHY IT MATTERS: " + hero["why"]
        for line in wrap_text(draw, why_text, f_why, col_w)[:2]:
            draw.text((x, y), line, font=f_why, fill=DARK_RED)
            y += 12

        # Source left, tier badge right. Fixed row so the three heroes
        # line up even when a WHY line wraps to one line instead of two.
        y = top + img_h + 6 + 18 + 64 + 2 + 16 + 24 + 4
        f_src = font(SANS, 11)
        draw.text((x, y), hero["src"], font=f_src, fill=SOFT_INK)
        tier = hero["tier"]
        f_badge = font(SANS_BOLD, 10)
        bw = text_width(draw, tier, f_badge) + 12
        draw_badge(draw, x + col_w - bw, y - 1, tier,
                   TIER_COLORS[tier], size=10, height=15)


def draw_mediums(draw, img):
    """4x3 grid of medium cards: strip image, region line, title, source."""
    draw.text((MARGIN, 404), "MORE OF THE DAY",
              font=font(SERIF_BOLD, 16), fill=INK)
    right = "EVERY PICTURE DATED \u00b7 EVERY STORY SOURCED"
    f_note = font(SANS, 10)
    draw.text((W - MARGIN - text_width(draw, right, f_note), 408),
              right, font=f_note, fill=SOFT_INK)

    col_w = 245
    row_h = 108
    img_h = 44
    xs = [MARGIN + i * (col_w + 8) for i in range(4)]
    ys = [424, 536, 648]
    for card, idx in zip(MEDIUMS, range(12)):
        x = xs[idx % 4]
        y = ys[idx // 4]
        pic = cover_image(os.path.join(BASE, "assets", card["img"]),
                          col_w, img_h)
        img.paste(pic, (x, y))
        draw.rectangle([x, y, x + col_w, y + img_h],
                       outline=(40, 40, 40), width=1)
        draw_number_disc(draw, x + 13, y + 13, card["n"], radius=10)

        # Region line with the tier badge at the right end.
        ry = y + img_h + 4
        f_reg = font(SANS_BOLD, 10)
        region = card["region"]
        draw.text((x, ry), "%s \u00b7 %s" % (region, card["cat"]),
                  font=f_reg, fill=REGION_COLORS[region])
        tier = card["tier"]
        f_badge = font(SANS_BOLD, 9)
        bw = text_width(draw, tier, f_badge) + 12
        draw_badge(draw, x + col_w - bw, ry - 1, tier,
                   TIER_COLORS[tier], size=9, height=14)

        # Title: bold sans, two lines, balanced so the second line is
        # never a lone short word (e.g. "-2.37%").
        ty = ry + 14
        f_title = font(SANS_BOLD, 16)
        for line in balanced_wrap(draw, card["title"], f_title, col_w):
            draw.text((x, ty), line, font=f_title, fill=INK)
            ty += 18

        # Source on a fixed row so sources line up across the row even
        # when a title takes only one line.
        draw.text((x, ry + 14 + 36 + 2), card["src"], font=font(SANS, 10),
                  fill=SOFT_INK)

# ---------------------------------------------------------------- map
def project(lon, lat, box_w, box_h):
    """Equirectangular projection into the map box (lat 84 to -58)."""
    x = (lon + 180.0) / 360.0 * box_w
    y = (84.0 - lat) / 142.0 * box_h
    return x, y


def draw_map(box_x, box_y, box_w, box_h):
    """World map on a pale ocean, land in tan, numbered region pins."""
    layer = Image.new("RGB", (box_w, box_h), MAP_OCEAN)
    md = ImageDraw.Draw(layer)
    with open(os.path.join(BASE, "land-110m.geojson")) as fh:
        geo = json.load(fh)
    for feature in geo["features"]:
        geom = feature["geometry"]
        polys = []
        if geom["type"] == "Polygon":
            polys = [geom["coordinates"]]
        elif geom["type"] == "MultiPolygon":
            polys = geom["coordinates"]
        for poly in polys:
            for ring in poly:
                lons = [c[0] for c in ring]
                # Rings crossing the antimeridian: shift the negative
                # longitudes so the polygon does not streak across.
                shifted = [(c[0] + 360.0 if (max(lons) - min(lons) > 180
                            and c[0] < 0) else c[0], c[1]) for c in ring]
                pts = [project(lon, lat, box_w, box_h)
                       for lon, lat in shifted]
                md.polygon(pts, fill=MAP_LAND, outline=MAP_LAND_EDGE)
    # Numbered pins, coloured by region.
    for n, lon, lat, region in PINS:
        px, py = project(lon, lat, box_w, box_h)
        r = 8
        md.ellipse([px - r, py - r, px + r, py + r],
                   fill=REGION_COLORS[region], outline=(255, 255, 255),
                   width=1)
        f_pin = font(SANS_BOLD, 9)
        label = str(n)
        w = text_width(md, label, f_pin)
        md.text((px - w / 2, py - 6), label, font=f_pin,
                fill=(255, 255, 255))
    return layer


def draw_bottom(draw, img):
    """Map + black ALSO block, region counts, tier legend, DATE CHECK."""
    # Section headers.
    draw.text((MARGIN, 760), "WHERE IT HAPPENED",
              font=font(SERIF_BOLD, 16), fill=INK)

    # Map and its region-count legend strip.
    map_w, map_h = 440, 160
    map_img = draw_map(MARGIN, 780, map_w, map_h)
    img.paste(map_img, (MARGIN, 780))
    draw.rectangle([MARGIN, 780, MARGIN + map_w, 780 + map_h],
                   outline=(40, 40, 40), width=1)
    lx = MARGIN
    ly = 944
    f_leg = font(SANS_BOLD, 9)
    for region, count in REGION_COUNTS:
        draw.rectangle([lx, ly + 2, lx + 9, ly + 11],
                       fill=REGION_COLORS[region])
        lx += 12
        label = "%s %d" % (region, count)
        draw.text((lx, ly), label, font=f_leg, fill=INK)
        lx += text_width(draw, label, f_leg) + 8

    # Black ALSO block: header plus 27 items in two columns. Each item
    # shrinks a step if its full line would overrun the column.
    ax, ay, aw = 458, 760, W - MARGIN - 458
    ah = 194
    draw.rectangle([ax, ay, ax + aw, ay + ah], fill=BLACK)
    f_also_h = font(SANS_BOLD, 13)
    draw.text((ax + 10, ay + 6), "ALSO ON FRIDAY 4 DECEMBER 2026",
              font=f_also_h, fill=(255, 255, 255))
    col_w = (aw - 20) // 2
    left_items = ALSO[:14]
    right_items = ALSO[14:]
    row_h = 11.8
    for col_idx, items in enumerate((left_items, right_items)):
        ix = ax + 10 + col_idx * col_w
        iy = ay + 26
        for num, headline, src, region in items:
            body = "%s \u2014 %s" % (headline, src)
            num_txt = "%d " % num
            size = 9
            while size >= 8:
                f_item = font(SANS_BOLD, size)
                total = (text_width(draw, num_txt, f_item)
                         + text_width(draw, body, f_item))
                if total <= col_w:
                    break
                size -= 1
            f_item = font(SANS_BOLD, size)
            draw.text((ix, iy), num_txt, font=f_item,
                      fill=REGION_COLORS[region])
            tx = ix + text_width(draw, num_txt, f_item)
            draw.text((tx, iy), body, font=f_item, fill=(255, 255, 255))
            iy += row_h

    # Tier legend: coloured dots plus definitions, centered.
    f_tier = font(SANS, 10)
    segments = []
    total_w = 0
    for tier, definition in TIER_DEFS:
        seg = "%s \u2014 %s" % (tier, definition)
        w = 12 + text_width(draw, seg, f_tier)
        segments.append((tier, seg, w))
        total_w += w + 26
    total_w -= 26
    x = (W - total_w) / 2
    y = 958
    for tier, seg, w in segments:
        draw.ellipse([x, y + 2, x + 8, y + 10], fill=TIER_COLORS[tier])
        draw.text((x + 11, y), seg, font=f_tier, fill=INK)
        x += w + 26

    # DATE CHECK: prominent red box, two lines.
    draw.rectangle([MARGIN, 974, W - MARGIN, 1006], fill=RED)
    f_dc1 = font(SANS_BOLD, 11)
    draw_centered(draw, W // 2, 977, DATE_CHECK_LINES[0], f_dc1,
                  (255, 255, 255))
    f_dc2 = fit_font(draw, DATE_CHECK_LINES[1], SANS_BOLD, 11,
                     CW - 16)
    draw_centered(draw, W // 2, 992, DATE_CHECK_LINES[1], f_dc2,
                  (255, 255, 255))

    # Footer.
    f_foot = font(SANS, 10)
    draw_centered(draw, W // 2, 1010,
                  "FRIDAY 4 DECEMBER 2026 \u00b7 ONE PAGE, ONE DAY",
                  f_foot, SOFT_INK)


def main():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    draw.rectangle([2, 2, W - 3, H - 3], outline=DARK_RED, width=2)
    draw_header(draw, img)
    draw_heroes(draw, img)
    draw_mediums(draw, img)
    draw_bottom(draw, img)
    out = os.path.join(BASE, "entry.png")
    img.save(out, "PNG")
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))


if __name__ == "__main__":
    main()
