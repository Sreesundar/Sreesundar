#!/usr/bin/env python3
"""Render the Sreesundar blueprint-CAD GitHub profile cards.

Input: data/contributions.json with {"days":[{"date":"YYYY-MM-DD","count":N}, ...]}.
Run STATIC=1 python scripts/render_cards.py for non-animated screenshot frames.
"""
from __future__ import annotations
import base64, json, os, subprocess, urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cards"
DATA = ROOT / "data" / "contributions.json"
STATIC = os.getenv("STATIC", "0") == "1"
BG, PANEL, GRID, BLUE, CYAN, WHITE, MUTED = "#071522", "#0B2031", "#17364A", "#55B8FF", "#7DE3F5", "#E7F4FC", "#8BA9BC"
FONT_URL = "https://fonts.gstatic.com/s/ibmplexmono/v20/-F63fjptAgt5VM-kVkqdyU8n5ig.ttf"

def font_data():
    cache = ROOT / ".cache" / "IBM-Plex-Mono.ttf"
    cache.parent.mkdir(exist_ok=True)
    try:
        if not cache.exists():
            urllib.request.urlretrieve(FONT_URL, cache)
        woff = cache.with_suffix(".woff")
        subprocess.run(["pyftsubset", str(cache), "--output-file=" + str(woff),
                        "--flavor=woff", "--unicodes=U+0000-00FF", "--layout-features=*"],
                       check=True, stdout=subprocess.DEVNULL)
        return "data:font/woff;base64," + base64.b64encode(woff.read_bytes()).decode()
    except Exception as exc:
        print("Font subset unavailable; using monospace fallback:", exc)
        return ""

FONT = font_data()
def svg_start(title, height, delay=0):
    face = f"@font-face{{font-family:IBM;src:url('{FONT}') format('woff');font-weight:100 700}}" if FONT else ""
    anim = "" if STATIC else f"""
      @keyframes rise{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:translateY(0)}}}}
      @keyframes draw{{from{{stroke-dashoffset:900}}to{{stroke-dashoffset:0}}}}
      .card{{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) {delay}s forwards}}
      .draw{{stroke-dasharray:900;stroke-dashoffset:900;animation:draw 1.5s ease-out {delay + .35}s forwards}}
      @media(prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important;opacity:1!important;transform:none!important;stroke-dashoffset:0!important}} .smil{{display:none!important}}}}
    """
    smil = "" if STATIC else f'<animate class="smil" attributeName="opacity" from="0" to="1" dur="0.8s" begin="{delay}s" fill="freeze"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100%" viewBox="0 0 1000 {height}" role="img" aria-label="{escape(title)}">
    <style>{face}
      text{{font-family:IBM,"SFMono-Regular",Consolas,monospace}} .title{{fill:{WHITE};font-size:28px;font-weight:700;letter-spacing:1px}}
      .label{{fill:{MUTED};font-size:14px;letter-spacing:2px}} .body{{fill:{WHITE};font-size:18px}}
      .accent{{fill:{BLUE}}} .panel{{fill:{PANEL};stroke:{GRID};stroke-width:2}}
      {anim}
    </style>
    <rect width="1000" height="{height}" rx="22" fill="{BG}"/>
    <g opacity=".28" stroke="{GRID}" stroke-width="1">
      {''.join(f'<path d="M{x} 0V{height}"/>' for x in range(40,1000,40))}
      {''.join(f'<path d="M0 {y}H1000"/>' for y in range(40,height,40))}
    </g>
    <path d="M18 54V18H54M946 18H982V54M18 {height-54}V{height-18}H54M946 {height-18}H982V{height-54}" fill="none" stroke="{BLUE}" stroke-width="2"/>
    <g class="card">{smil}'''

def svg_end():
    return "</g></svg>"

def save(name, content):
    (OUT / name).write_text(content + "\n", encoding="utf-8")

def card_shell(title, height, delay, inner):
    return svg_start(title, height, delay) + inner + svg_end()

def load_data():
    if not DATA.exists():
        return {"days":[]}
    return json.loads(DATA.read_text(encoding="utf-8"))

def normalized_days(data):
    result = {}
    for item in data.get("days", []):
        try: result[date.fromisoformat(item["date"])] = max(0, int(item.get("count", 0)))
        except (ValueError, KeyError, TypeError): pass
    today = date.today()
    start = today - timedelta(days=364)
    return [(start + timedelta(days=i), result.get(start + timedelta(days=i), 0)) for i in range(365)]

def activity_stats(days):
    today = date.today()
    counts = dict(days)
    streak, cursor = 0, today
    if counts.get(cursor, 0) == 0: cursor -= timedelta(days=1)
    while counts.get(cursor, 0) > 0:
        streak += 1
        cursor -= timedelta(days=1)
    active = sum(v > 0 for _, v in days)
    busiest = max(days, key=lambda x:x[1]) if days else (today, 0)
    return streak, active, busiest

def main():
    OUT.mkdir(exist_ok=True)
    stale = OUT / "links.svg"
    if stale.exists(): stale.unlink()
    days = normalized_days(load_data())
    streak, active, busiest = activity_stats(days)
    monthly = defaultdict(int)
    for d, n in days:
        monthly[d.strftime("%b")] += n
    month_keys = []
    for i in range(11, -1, -1):
        d = date.today().replace(day=1) - timedelta(days=1)
        # month arithmetic anchored to current month
        y, m = date.today().year, date.today().month - i
        while m <= 0: y -= 1; m += 12
        month_keys.append(date(y,m,1).strftime("%b"))
    values = [monthly[k] for k in month_keys]
    maxv = max(values or [1]) or 1

    save("hero.svg", card_shell("Sreesundar profile", 270, 0, f'''
      <text x="58" y="65" class="label">ENGINEERING / DIGITAL SYSTEMS / 2026</text>
      <text x="55" y="145" fill="{WHITE}" font-size="66" font-weight="700">SREESUNDAR</text>
      <path d="M58 170H942" stroke="{BLUE}" stroke-width="3" class="draw"/>
      <text x="60" y="211" class="body">ECE student building at the intersection of VLSI, embedded systems</text>
      <text x="60" y="239" class="body">and software — from RTL experiments to hardware prototypes.</text>
      <text x="940" y="65" text-anchor="end" class="label">SEC / INDIA</text>'''))

    tiles = [
      ("github.svg","GITHUB","Explore code","https://github.com/Sreesundar"),
      ("scout-link.svg","FLAGSHIP","SCOUT project","https://github.com/Sreesundar/scout"),
      ("repositories.svg","REPOSITORIES","All builds","https://github.com/Sreesundar?tab=repositories")]
    for i,(filename,tag,desc,url) in enumerate(tiles):
        inner = f\'''<a xlink:href="{url}"><rect x="40" y="35" width="920" height="110" rx="12" fill="{PANEL}" stroke="{BLUE}" stroke-width="2"/>
        <text x="70" y="75" class="label">{tag}</text><text x="70" y="120" class="title" font-size="25">{desc}</text>
        <path d="M900 58h20v20m-20 -20l-20 20" fill="none" stroke="{CYAN}" stroke-width="2"/></a>\'''
        save(filename, card_shell(tag, 180, .45+i*.2, inner))

    bars = ""
    for i,(label,val) in enumerate(zip(month_keys,values)):
        x = 65+i*74
        h = max(4, 90*val/maxv)
        bars += f'''<rect x="{x}" y="{175-h}" width="42" height="{h}" rx="5" fill="{BLUE}" opacity=".85"/>
        <text x="{x+21}" y="199" text-anchor="middle" class="label" font-size="11">{label}</text>
        <text x="{x+21}" y="{165-h}" text-anchor="middle" fill="{CYAN}" font-size="11">{val}</text>'''
    save("activity.svg", card_shell("Monthly contribution activity", 260, .9, f'''
      <text x="58" y="55" class="label">CONTRIBUTIONS / LAST 12 MONTHS</text>{bars}
      <path d="M58 180H940" stroke="{GRID}" stroke-width="2"/>
      <text x="60" y="238" class="title" font-size="24">{streak}</text><text x="60" y="257" class="label">CURRENT STREAK</text>
      <text x="370" y="238" class="title" font-size="24">{active}</text><text x="370" y="257" class="label">ACTIVE DAYS / 365</text>
      <text x="680" y="238" class="title" font-size="24">{busiest[0].strftime("%d %b")} · {busiest[1]}</text><text x="680" y="257" class="label">BUSIEST DAY</text>'''))

    repos = [
      ("scout","Village intelligence dashboard · Python / Streamlit","01"),
      ("8bit-PRNG-using-LFSR","8-bit LFSR pseudo-random number generator · Verilog","02"),
      ("19EC408_MPMC","Microprocessors and microcontrollers lab work","03"),
      ("EC1538-CMOS-VLSI-Design","CMOS VLSI design experiments and notes","04")]
    for i,(name,desc,num) in enumerate(repos):
        inner = f'''<text x="58" y="58" class="label">FEATURED REPOSITORY / {num}</text>
        <text x="58" y="119" class="title" font-size="34">{escape(name)}</text>
        <path d="M58 145H940" stroke="{BLUE}" stroke-width="2"/>
        <text x="58" y="190" class="body">{escape(desc)}</text>
        <text x="940" y="225" text-anchor="end" class="label">VIEW SOURCE ↗</text>
        <a xlink:href="https://github.com/Sreesundar/{name}"><rect x="40" y="25" width="920" height="220" fill="transparent"/></a>'''
        save(name + ".svg", card_shell(name, 270, 1.4+i*.45, inner))

    # GitHub-style 52-week contribution heatmap in the established blueprint blue.
    recent = days[-364:]
    cells = ""
    for idx,(d,n) in enumerate(recent):
        col, row = divmod(idx,7)
        level = 0 if n==0 else 1 if n<2 else 2 if n<5 else 3 if n<10 else 4
        opacity = [.12,.32,.52,.75,1][level]
        x,y = 62+col*16, 72+row*18
        cells += f'<rect x="{x}" y="{y}" width="11" height="13" rx="2" fill="{BLUE}" opacity="{opacity}"><title>{d.isoformat()}: {n} contributions</title></rect>'
    save("contributions.svg", card_shell("Contribution graph", 245, 3.6, f'''
      <text x="58" y="45" class="label">CONTRIBUTION MAP / 52 WEEKS</text>{cells}
      <text x="62" y="220" class="label">{recent[0][0].strftime("%b %Y")} — {recent[-1][0].strftime("%b %Y")}</text>
      <text x="940" y="220" text-anchor="end" class="label">LOW ▪ ▪ ▪ ▪ HIGH</text>'''))
    print("Rendered:", ", ".join(p.name for p in sorted(OUT.glob("*.svg"))))

if __name__ == "__main__":
    main()
