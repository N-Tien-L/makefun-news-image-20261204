"""Render entry.png: the Friday 4 December 2026 world-news broadsheet.

Usage: python tools/build_entry.py <countries.geojson> [out.png] [preview.png]

The map is drawn from Natural Earth 110m country outlines (public domain),
passed in as a path; the GeoJSON itself is not part of the repository.
Layout: masthead date, lead banner, drawn world map with nine callouts,
a 15-story grid in three regional columns, an "also today" ticker and a
source line. Layout checks (callouts inside the map frame, no overlaps,
no overflowing text) are printed as ISSUE lines.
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
MUTED = (62, 64, 72)
RULE = (30, 32, 40)
LAND = (234, 224, 200)
SEA = (208, 223, 233)
GRATICULE = (194, 211, 223)
COAST = (150, 136, 110)
DIVIDER = (200, 192, 176)
WHITE = (255, 255, 255)

# region colours
C_EU = (178, 30, 30)
C_ME = (190, 92, 6)
C_AS = (13, 110, 138)
C_NA = (30, 72, 200)
C_AF = (138, 62, 16)
C_SA = (22, 120, 60)
C_OC = (118, 40, 190)

# ------------------------------------------------------------------ map frame
MX0, MY0, MX1 = 10, 156, 1014
LON0, LON1, LAT0, LAT1 = -130.0, 180.0, 72.0, -43.0
SCALE = (MX1 - MX0) / (LON1 - LON0)
MY1 = int(MY0 + (LAT0 - LAT1) * SCALE)
PAD = 10  # callouts keep this far inside the frame


def proj(lon, lat):
    """Equirectangular projection into canvas pixels."""
    return MX0 + (lon - LON0) * SCALE, MY0 + (LAT0 - lat) * SCALE


HIGHLIGHT = {
    "Ukraine": C_EU, "Italy": C_EU, "Iran": C_ME, "North Korea": C_AS,
    "South Korea": C_AS, "United States of America": C_NA,
    "Dem. Rep. Congo": C_AF, "Brazil": C_SA, "Australia": C_OC,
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
        fill = tint(HIGHLIGHT[name], 0.45) if name in HIGHLIGHT else LAND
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


# ------------------------------------------------------------------ callouts
# (tag, label lines, colour, anchor (lon, lat), chip x, chip y)
CHIPS = [
    ("USA · ECONOMY", ["JOBS REPORT DUE"], C_NA, (-77.0, 38.9), 30, 172),
    ("UKRAINE · LEAD", ["KYIV MOURNS 13 DEAD"], C_EU, (30.5, 50.4), 566, 168),
    ("ITALY", ["GENERAL STRIKE"], C_EU, (12.5, 41.9), 268, 282),
    ("STRAIT OF HORMUZ", ["IRAN CLAIMS MINE HITS"], C_ME, (56.3, 26.6), 586, 350),
    ("N. KOREA", ["KIM BACK", "FROM CHINA"], C_AS, (125.7, 39.0), 864, 168),
    ("S. KOREA", ["YOON APPEAL", "RULING"], C_AS, (127.0, 37.5), 850, 282),
    ("DR CONGO", ["EBOLA DEATHS 6,100+"], C_AF, (23.0, -2.5), 556, 432),
    ("BRAZIL", ["GANGS IN 423", "AMAZON TOWNS"], C_SA, (-60.0, -3.5), 34, 404),
    ("AUSTRALIA", ["WOOLWORTHS", "CYBER PROBE"], C_OC, (151.2, -33.9), 832, 384),
]


def chip_boxes(d):
    f_tag, f_lab = font(SANS_B, 12), font(NARROW_B, 22)
    boxes = []
    for tag, lines, col, anchor, x, y in CHIPS:
        w = int(max([d.textlength(t, font=f_lab) for t in lines] + [d.textlength(tag, font=f_tag)]) + 18)
        h = 20 + 24 * len(lines) + 2
        boxes.append(dict(x=x, y=y, w=w, h=h, col=col, tag=tag, lines=lines, anchor=proj(*anchor)))
    return boxes, f_tag, f_lab


def check_chips(boxes):
    issues = []
    for b in boxes:
        if b["x"] < MX0 + PAD or b["y"] < MY0 + PAD or b["x"] + b["w"] + 3 > MX1 - PAD or b["y"] + b["h"] + 3 > MY1 - PAD:
            issues.append(f"chip outside frame: {b['tag']} ({b['x']},{b['y']},{b['w']}x{b['h']})")
    for i, a in enumerate(boxes):
        for c in boxes[i + 1:]:
            if not (a["x"] + a["w"] + 6 < c["x"] or c["x"] + c["w"] + 6 < a["x"]
                    or a["y"] + a["h"] + 6 < c["y"] or c["y"] + c["h"] + 6 < a["y"]):
                issues.append(f"chips overlap: {a['tag']} / {c['tag']}")
        for c in boxes:
            ax, ay = c["anchor"]
            if a["x"] - 6 <= ax <= a["x"] + a["w"] + 6 and a["y"] - 6 <= ay <= a["y"] + a["h"] + 6:
                issues.append(f"chip {a['tag']} covers anchor of {c['tag']}")
    return issues


def draw_chips(canvas):
    d = ImageDraw.Draw(canvas)
    boxes, f_tag, f_lab = chip_boxes(d)
    for b in boxes:  # leader lines under the chips
        ax, ay = b["anchor"]
        tx = min(max(ax, b["x"]), b["x"] + b["w"])
        ty = min(max(ay, b["y"]), b["y"] + b["h"])
        d.line([(ax, ay), (tx, ty)], fill=INK, width=2)
    for b in boxes:
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        d.rectangle([x + 3, y + 3, x + w + 3, y + h + 3], fill=(128, 124, 116))
        d.rectangle([x, y, x + w, y + h], fill=b["col"])
        d.text((x + 9, y + 4), b["tag"], font=f_tag, fill=(255, 236, 196))
        for i, line in enumerate(b["lines"]):
            d.text((x + 9, y + 18 + 24 * i), line, font=f_lab, fill=WHITE)
    for b in boxes:  # anchor dots on top
        ax, ay = b["anchor"]
        d.ellipse([ax - 6, ay - 6, ax + 6, ay + 6], fill=b["col"], outline=WHITE, width=2)
    return check_chips(boxes)


# ------------------------------------------------------------------ story grid
COLUMNS = [
    ("AMERICAS", C_NA, [
        ("ECONOMY · USA", C_NA, "November Jobs Report Due",
         "Payrolls seen near 86-90K at 8:30 ET, jobless 4.1%; last big read before the Fed's 9 Dec call."),
        ("TECH · USA", C_NA, "Nvidia's Huang Faces Senate",
         "Concedes top AI chips were smuggled to China; denies leaking classified information."),
        ("MARKETS", C_NA, "Bitcoin Sinks Nearly 14%",
         "Crypto market value drops below $2 trillion amid post-quantum encryption fears."),
        ("POLITICS · USA", C_NA, "Trump: Hegseth Report 'False'",
         "Denies Post report he may replace defense chief; White House lists 63 pardons."),
        ("CRIME · BRAZIL", C_SA, "Gangs in 423 Amazon Towns",
         "Criminal groups present in 423 of 773 municipalities, double three years ago, report says."),
    ]),
    ("EUROPE · MIDEAST · AFRICA", C_EU, [
        ("LABOUR · ITALY", C_EU, "Italy's 24-Hour General Strike",
         "Base unions halt trains 9pm-9pm; flights, schools and hospitals hit in row over pensions, arms."),
        ("ENERGY · IRAN", C_ME, "Iran Claims Hormuz Mine Hits",
         "Guards say tankers on 'unauthorised' routes struck mines; claims unverified as US blockade holds."),
        ("POLITICS · ISRAEL", C_ME, "Six MPs Quit Bennett's Party",
         "Defectors in talks with Eisenkot, a new blow to the opposition leader's bid."),
        ("HEALTH · DR CONGO", C_AF, "Ebola Deaths Pass 6,100",
         "More than 12,000 cases in Congo's worst outbreak; experimental vaccine trials due in the east."),
        ("HUNGER · HORN OF AFRICA", C_AF, "UN Warns of Famine Risk",
         "Guterres flags Sudan, South Sudan and Somalia; aid appeals face a $2.8bn gap."),
    ]),
    ("ASIA · PACIFIC", C_AS, [
        ("DIPLOMACY · N. KOREA", C_AS, "Kim Back From China Visit",
         "His train crossed home early Friday after a first state visit; calls China ties his 'first strategic task'."),
        ("LAW · S. KOREA", C_AS, "Yoon Drone Appeal Ruling",
         "Seoul High Court rules on the ex-president's 30-year term for sending drones over Pyongyang."),
        ("CLIMATE · HONG KONG", C_AS, "December Heat Record: 28.9°C",
         "City logs 28.9°C, its warmest December reading on record, The Standard reports."),
        ("BUSINESS · AUSTRALIA", C_OC, "Woolworths Cyber Probe",
         "Supermarket giant investigates a cyber incident, AFR reports; Brisbane 2032 names its CEO."),
        ("SPORT", C_OC, "McIntosh Wins 400m Free",
         "Canadian takes US Open swim title; chess worlds Game 8 in Geneva, Sindarov leading."),
    ]),
]

ALSO = ("USFK chief: allies plan to block China, Russia in a Korea war  •  Haiti: Salvadoran troops seize sites "
        "from gangs  •  Korean won at two-year high  •  Canada's fast-track projects bill clears Commons  •  "
        "Zelenskyy presses for more interceptors  •  Investors trim TSMC after Nvidia hearing  •  "
        "State Dept's top lawyer resigns  •  Trump signs permitting-reform bill  •  Tesla-SpaceX: no merger "
        "deal yet  •  Seoul bus drivers win ₩12.1bn back pay")

SOURCES = ("Sources: Reuters, AP, AFP, KCNA, Yonhap, SBS, Al Jazeera, CNBC, AFR, The Standard, RFI/FS Italiane. "
           "Iranian claims attributed; unverified.")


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


def wrap_items(d, items, f, maxw):
    """Wrap ticker items without splitting any item across lines."""
    lines, cur = [], ""
    for item in items:
        trial = f"{cur}  •  {item}" if cur else item
        if d.textlength(trial, font=f) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = item
    if cur:
        lines.append(cur)
    return lines


def draw_grid(canvas, y0, y1):
    d = ImageDraw.Draw(canvas)
    f_col, f_tag, f_head, f_body = font(SANS_B, 13), font(SANS_B, 11), font(SERIF_B, 19), font(SANS, 13)
    colw = (W - 20) / 3
    hy = y0 + 22  # below the column headers
    rowh = (y1 - hy) / 5
    issues = []
    for ci, (title, tcol, items) in enumerate(COLUMNS):
        x0 = 10 + ci * colw
        d.rectangle([x0 + 6, y0 + 2, x0 + colw - 6, y0 + 19], fill=tcol)
        d.text((x0 + 12, y0 + 2), title, font=f_col, fill=WHITE)
        if ci:
            d.line([(x0, y0 + 24), (x0, y1 - 4)], fill=DIVIDER, width=1)
        for ri, (tag, col, head, body) in enumerate(items):
            yy = hy + ri * rowh
            if ri:
                d.line([(x0 + 10, yy), (x0 + colw - 10, yy)], fill=DIVIDER, width=1)
            px = x0 + 12
            d.rectangle([px, yy + 7, px + 4, yy + 18], fill=col)
            d.text((px + 10, yy + 4), tag, font=f_tag, fill=col)
            if d.textlength(head, font=f_head) > colw - 22:
                issues.append(f"headline too wide: {head}")
            d.text((px, yy + 18), head, font=f_head, fill=INK)
            lines = wrap(d, body, f_body, colw - 26)
            if len(lines) > 2:
                issues.append(f"body over 2 lines: {head}")
            for li, line in enumerate(lines[:2]):
                d.text((px, yy + 42 + li * 16), line, font=f_body, fill=MUTED)
    return issues


def count_stories():
    return 1 + sum(len(c[2]) for c in COLUMNS) + len(ALSO.split("•"))


def render(geojson_path):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=C_EU)
    # masthead: the date is the headline
    d.text((12, 11), "FRIDAY 4 DECEMBER 2026", font=font(SERIF_B, 50), fill=INK)
    f_k = font(SANS_B, 14)
    n = count_stories()
    for i, (t, col) in enumerate([("THE DAY'S WORLD NEWS", C_EU), (f"{n} STORIES", INK),
                                  ("ALL 6 CONTINENTS", MUTED)]):
        d.text((W - 12 - d.textlength(t, font=f_k), 13 + i * 18), t, font=f_k, fill=col)
    d.line([(10, 72), (W - 10, 72)], fill=RULE, width=3)
    # lead banner
    d.rectangle([10, 79, W - 10, 148], fill=(146, 18, 18))
    d.rectangle([10, 79, 92, 148], fill=INK)
    f_lead = font(SANS_B, 22)
    d.text((51 - d.textlength("LEAD", font=f_lead) / 2, 99), "LEAD", font=f_lead, fill=WHITE)
    d.text((106, 83), "Kyiv mourns 13 civilians killed in Russian strikes",
           font=font(SERIF_B, 27), fill=WHITE)
    d.text((107, 120), "Friday declared day of mourning  •  Obolon mall hit, 4 killed  •  Opera and German "
           "embassy damaged  •  Berlin summons Russian envoy", font=font(SANS, 15), fill=(255, 228, 220))
    # map
    draw_map(img, geojson_path)
    issues = draw_chips(img)
    # grid
    gy0, gy1 = MY1 + 6, 938
    issues += draw_grid(img, gy0, gy1)
    d.line([(10, gy1 + 2), (W - 10, gy1 + 2)], fill=RULE, width=2)
    # ticker
    d.rectangle([10, 946, 112, 966], fill=INK)
    d.text((18, 948), "ALSO TODAY", font=font(SANS_B, 13), fill=WHITE)
    f_a = font(SANS, 13)
    lines = wrap_items(d, ALSO.split("  •  "), f_a, W - 140)
    if len(lines) > 3:
        issues.append("ticker over 3 lines")
    for i, line in enumerate(lines[:3]):
        d.text((122, 945 + i * 18), line, font=f_a, fill=INK)
    d.text((12, 1006), SOURCES, font=font(SANS, 11), fill=MUTED)
    return img, issues


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    out = Path(argv[2]) if len(argv) > 2 else Path(__file__).resolve().parent.parent / "entry.png"
    img, issues = render(argv[1])
    img.save(out, optimize=True)
    if len(argv) > 3:
        img.resize((300, 300), Image.LANCZOS).save(argv[3])
    print(f"wrote {out} ({out.stat().st_size} bytes), {count_stories()} stories, map bottom {MY1}")
    for issue in issues:
        print("ISSUE:", issue)


if __name__ == "__main__":
    main(sys.argv)
