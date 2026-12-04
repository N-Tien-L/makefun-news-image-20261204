"""Render entry.png: the Friday 4 December 2026 world-news broadsheet.

Usage: python tools/build_entry.py <countries.geojson> [out.png] [preview.png]

The map is drawn from Natural Earth 110m country outlines (public domain),
passed in as a path; the GeoJSON itself is not part of the repository.
Layout: masthead date, lead banner, drawn world map with callout chips,
a 12-story continent-coded grid, an "also today" ticker and a source line.
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(r"C:\Windows\Fonts")
SERIF_B = "georgiab.ttf"
SANS_B = "segoeuib.ttf"
SANS = "segoeui.ttf"
NARROW_B = "ARIALNB.TTF"


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


W = H = 1024
PAPER = (248, 244, 234)
INK = (20, 22, 28)
MUTED = (70, 72, 80)
RULE = (30, 32, 40)
LAND = (233, 222, 196)
SEA = (206, 222, 232)
GRATICULE = (192, 210, 222)
COAST = (150, 136, 110)
DIVIDER = (200, 192, 176)

# continent colours
C_EU = (185, 28, 28)
C_ME = (194, 95, 6)
C_AS = (14, 116, 144)
C_NA = (29, 78, 216)
C_AF = (146, 64, 14)
C_SA = (21, 128, 61)
C_OC = (126, 34, 206)

# ------------------------------------------------------------------ map frame
MX0, MY0, MX1 = 10, 168, 1014
LON0, LON1, LAT0, LAT1 = -130.0, 180.0, 72.0, -46.0
SCALE = (MX1 - MX0) / (LON1 - LON0)
MY1 = int(MY0 + (LAT0 - LAT1) * SCALE)


def proj(lon, lat):
    """Equirectangular projection into canvas pixels."""
    return MX0 + (lon - LON0) * SCALE, MY0 + (LAT0 - lat) * SCALE


HIGHLIGHT = {
    "Ukraine": C_EU, "Italy": C_EU, "Iran": C_ME, "North Korea": C_AS,
    "South Korea": C_AS, "China": C_AS, "United States of America": C_NA,
    "Nigeria": C_AF, "Dem. Rep. Congo": C_AF, "Argentina": C_SA,
    "Australia": C_OC,
}


def tint(c, a):
    return tuple(int(LAND[i] * (1 - a) + c[i] * a) for i in range(3))


def draw_map(canvas, geojson_path):
    k = 2  # supersample, then downscale for smooth coastlines
    mw, mh = (MX1 - MX0) * k, (MY1 - MY0) * k
    img = Image.new("RGB", (mw, mh), SEA)
    d = ImageDraw.Draw(img)
    for lon in range(-120, 181, 30):
        x = (proj(lon, 0)[0] - MX0) * k
        d.line([(x, 0), (x, mh)], fill=GRATICULE, width=2)
    for lat in range(-30, 71, 30):
        y = (proj(0, lat)[1] - MY0) * k
        d.line([(0, y), (mw, y)], fill=GRATICULE, width=2)
    data = json.load(open(geojson_path, encoding="utf-8"))
    for feat in data["features"]:
        name = feat["properties"].get("NAME")
        if name == "Antarctica":
            continue
        geom = feat["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        fill = tint(HIGHLIGHT[name], 0.42) if name in HIGHLIGHT else LAND
        for poly in polys:
            pts = []
            for lon, lat in poly[0]:
                x, y = proj(lon, lat)
                pts.append(((x - MX0) * k, (y - MY0) * k))
            if len(pts) > 2:
                d.polygon(pts, fill=fill, outline=COAST)
                d.line(pts + [pts[0]], fill=COAST, width=2)
    img = img.resize((MX1 - MX0, MY1 - MY0), Image.LANCZOS)
    canvas.paste(img, (MX0, MY0))
    ImageDraw.Draw(canvas).rectangle([MX0, MY0, MX1 - 1, MY1 - 1], outline=RULE, width=2)


# ------------------------------------------------------------------ callout chips
# (tag, label, colour, anchors as (lon, lat), chip x, chip y)
CHIPS = [
    ("UKRAINE  ·  LEAD", "KYIV: MALL, OPERA, EMBASSY HIT", C_EU, [(30.5, 50.4)], 516, 178),
    ("ITALY", "24-HOUR GENERAL STRIKE", C_EU, [(12.5, 42.5)], 240, 254),
    ("STRAIT OF HORMUZ", "IRAN CLAIMS MINE HIT", C_ME, [(56.3, 26.6)], 560, 372),
    ("N. KOREA", "KIM HOME FROM CHINA", C_AS, [(125.7, 39.0)], 826, 186),
    ("S. KOREA", "YOON APPEAL VERDICT", C_AS, [(127.0, 37.5)], 812, 324),
    ("USA  ·  ECONOMY", "NOV. JOBS REPORT DUE", C_NA, [(-77.0, 38.9)], 104, 318),
    ("USA  ·  TECH", "SENATE GRILLS NVIDIA'S HUANG", C_NA, [(-77.0, 38.9)], 22, 196),
    ("NIGERIA", "52+ KILLED IN RAIDS", C_AF, [(5.5, 10.0)], 296, 380),
    ("DR CONGO", "EBOLA: 12,254 CASES", C_AF, [(23.0, -2.5)], 404, 436),
    ("ARGENTINA", "SENATE BACKS PRIMARY HALT", C_SA, [(-58.4, -34.6)], 268, 486),
    ("AUSTRALIA", "BRISBANE 2032 NAMES CEO", C_OC, [(153.0, -27.5)], 596, 486),
]


def draw_chips(canvas):
    d = ImageDraw.Draw(canvas)
    f_tag = font(SANS_B, 11)
    f_lab = font(NARROW_B, 19)
    boxes = []
    for tag, label, col, anchors, x, y in CHIPS:
        w = int(max(d.textlength(label, font=f_lab), d.textlength(tag, font=f_tag)) + 16)
        boxes.append((x, y, w, 42, col, tag, label, anchors))
    for x, y, w, h, col, _, _, anchors in boxes:  # leader lines under the chips
        for lon, lat in anchors:
            ax, ay = proj(lon, lat)
            d.line([(ax, ay), (min(max(ax, x), x + w), min(max(ay, y), y + h))], fill=INK, width=2)
    for x, y, w, h, col, tag, label, _ in boxes:
        d.rectangle([x + 2, y + 2, x + w + 2, y + h + 2], fill=(120, 120, 120))
        d.rectangle([x, y, x + w, y + h], fill=col)
        d.text((x + 8, y + 3), tag, font=f_tag, fill=(255, 238, 200))
        d.text((x + 8, y + 16), label, font=f_lab, fill=(255, 255, 255))
    for *_, col, _, _, anchors in boxes:  # anchor dots on top
        for lon, lat in anchors:
            ax, ay = proj(lon, lat)
            d.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], fill=col, outline=(255, 255, 255), width=2)


# ------------------------------------------------------------------ story grid
GRID = [
    [  # Americas + Oceania
        ("USA · ECONOMY", C_NA, "US Jobs Report Due",
         "Nov. payrolls at 8:30 ET: ~86-90K jobs, 4.1% jobless expected; Fed decides next week."),
        ("USA · TECH", C_NA, "Senate Grills Nvidia's Huang",
         "Questioned over AI chips smuggled to China; Sen. Warren says she'll seek perjury referral."),
        ("ARGENTINA · POLITICS", C_SA, "Senate Votes to Halt Primaries",
         "Senate moves to suspend 2027 presidential primaries; row with Chile over a Falklands flight."),
        ("AUSTRALIA · OLYMPICS", C_OC, "Brisbane 2032 Names Its CEO",
         "John O'Sullivan to lead the Games body; Woolworths probes a cyber incident."),
    ],
    [  # Europe, Middle East, Africa
        ("ITALY · LABOUR", C_EU, "Italy 24-Hour General Strike",
         "Grassroots unions CUB, SGB, SI Cobas stage national walkout; rail halted 9pm-9pm."),
        ("IRAN · ENERGY", C_ME, "Iran Claims Hormuz Mine Hit",
         "IRGC says tanker on 'unauthorised route' struck mine (unverified); US blockade holds."),
        ("NIGERIA · SECURITY", C_AF, "52+ Killed in Niger State",
         "Two days of coordinated attacks in Borgu area, officials say."),
        ("DR CONGO · HEALTH", C_AF, "Ebola Toll Passes 6,000",
         "12,254 cases and 6,025 deaths, a fatality rate near 50%, authorities report."),
    ],
    [  # Asia + global tech
        ("N. KOREA · CHINA", C_AS, "Kim Back From China Visit",
         "First state visit ends; his train crossed back early Friday, KCNA says. Xi pledged closer ties."),
        ("S. KOREA · LAW", C_AS, "Yoon Appeal Verdict Due",
         "Seoul appeals court rules on ex-president's 30-year term over drones sent to Pyongyang."),
        ("AI · MARKETS", C_NA, "Cognition Valued at $78B",
         "AI coder raises $3B+; Anthropic set to join Nasdaq-100 on 21 December."),
        ("CHINA · AI", C_AS, "Alibaba Releases Qwen4",
         "Open Qwen4-35B under Apache 2.0; NSA urges shift to post-quantum encryption."),
    ],
]

ALSO = ("UN chief: 150+ merchant ships attacked in Mideast this year  •  USFK chief: allies plan for "
        "China or Russia stepping into a Korea war  •  Korean won at two-year high  •  Seoul bus "
        "drivers win ₩12.1bn back pay  •  Summer McIntosh wins 400m free at US Open")

SOURCES = ("Sources: Reuters, AP, AFP, KCNA, Yonhap, Meduza, CNBC, Bloomberg, Italy transport ministry. "
           "Claims attributed where unverified.")


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=f) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_grid(canvas, y0, y1):
    d = ImageDraw.Draw(canvas)
    f_tag, f_head, f_body = font(SANS_B, 12), font(SERIF_B, 20), font(SANS, 14)
    colw, rowh = (W - 20) / 3, (y1 - y0) / 4
    issues = []
    for ci, column in enumerate(GRID):
        x0 = 10 + ci * colw
        if ci:
            d.line([(x0, y0 + 4), (x0, y1 - 4)], fill=DIVIDER, width=1)
        for ri, (tag, col, head, body) in enumerate(column):
            yy = y0 + ri * rowh
            if ri:
                d.line([(x0 + 10, yy), (x0 + colw - 10, yy)], fill=DIVIDER, width=1)
            px = x0 + 12
            d.rectangle([px, yy + 9, px + 4, yy + 21], fill=col)
            d.text((px + 10, yy + 7), tag, font=f_tag, fill=col)
            if d.textlength(head, font=f_head) > colw - 20:
                issues.append(f"headline too wide: {head}")
            d.text((px, yy + 23), head, font=f_head, fill=INK)
            lines = wrap(d, body, f_body, colw - 26)
            if len(lines) > 2:
                issues.append(f"body over 2 lines: {head}")
            for li, line in enumerate(lines[:2]):
                d.text((px, yy + 50 + li * 18), line, font=f_body, fill=MUTED)
    return issues


def render(geojson_path):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=C_EU)
    # masthead: the date is the headline
    d.text((12, 12), "FRIDAY 4 DECEMBER 2026", font=font(SERIF_B, 50), fill=INK)
    f_k = font(SANS_B, 14)
    for i, (t, col) in enumerate([("THE WORLD'S NEWS", C_EU), ("22 STORIES", INK), ("ALL 6 CONTINENTS", MUTED)]):
        d.text((W - 12 - d.textlength(t, font=f_k), 14 + i * 18), t, font=f_k, fill=col)
    d.line([(10, 74), (W - 10, 74)], fill=RULE, width=3)
    # lead banner
    d.rectangle([10, 82, W - 10, 160], fill=(150, 18, 18))
    d.rectangle([10, 82, 92, 160], fill=INK)
    f_lead = font(SANS_B, 22)
    d.text((51 - d.textlength("LEAD", font=f_lead) / 2, 105), "LEAD", font=f_lead, fill=(255, 255, 255))
    d.text((106, 88), "Russia strikes Kyiv in daylight for a third straight day",
           font=font(SERIF_B, 27), fill=(255, 255, 255))
    d.text((107, 128), "Obolon shopping mall hit, 4 dead  •  National Opera and German embassy damaged"
           "  •  Berlin summons Russian envoy", font=font(SANS, 16), fill=(255, 228, 220))
    # map
    draw_map(img, geojson_path)
    draw_chips(img)
    # grid
    gy0, gy1 = MY1 + 6, 948
    issues = draw_grid(img, gy0, gy1)
    d.line([(10, gy1 + 2), (W - 10, gy1 + 2)], fill=RULE, width=2)
    # ticker
    d.rectangle([10, 956, 112, 976], fill=INK)
    d.text((18, 958), "ALSO TODAY", font=font(SANS_B, 13), fill=(255, 255, 255))
    f_a = font(SANS, 13)
    lines = wrap(d, ALSO, f_a, W - 140)
    if len(lines) > 2:
        issues.append("ticker over 2 lines")
    for i, line in enumerate(lines[:2]):
        d.text((122, 957 + i * 19), line, font=f_a, fill=INK)
    d.text((12, 1002), SOURCES, font=font(SANS, 11), fill=MUTED)
    return img, issues


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    out = Path(argv[2]) if len(argv) > 2 else Path(__file__).resolve().parent.parent / "entry.png"
    img, issues = render(argv[1])
    img.save(out, optimize=True)
    if len(argv) > 3:
        img.resize((300, 300), Image.LANCZOS).save(argv[3])
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    for issue in issues:
        print("ISSUE:", issue)


if __name__ == "__main__":
    main(sys.argv)
