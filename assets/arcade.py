#!/usr/bin/env python3
"""Retro red-neon arcade panels for the GitHub profile README.

Writes every panel to profile/*.svg. Text is drawn with a hand-made 5x7 pixel
font (GitHub strips web fonts from SVG images), so everything stays pixel-crisp.

Data (pinned repos, stats, streaks) comes from the GitHub GraphQL API:
  - in Actions: GITHUB_TOKEN env var
  - locally:    your `gh` CLI login
Run: python3 assets/arcade.py [games_dir]
games_dir holds the *-contribution-graph-dark.svg files made by
abozanona/pacman-contribution-graph (default: dist/); they get recoloured red.
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

# ----------------------------- edit me ---------------------------------------
LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "angseleong")
NAME = "AXELEON"
TAGLINE = "WEB DEV * CYSEC * DOING ANYTHING"
CLASS = "WEB DEV / CYSEC"
SPECIAL = "DOING ANYTHING"
SKILLS = [("WEB DEV", 9), ("CYSEC", 8), ("DEBUGGING", 7), ("CAFFEINE", 10)]  # out of 10
INVENTORY = [  # (skillicons.dev id, label <= 6 chars)
    [("html", "HTML"), ("css", "CSS"), ("js", "JS"), ("ts", "TS"), ("react", "REACT"),
     ("nextjs", "NEXT"), ("tailwind", "TWIND"), ("nodejs", "NODE"), ("vite", "VITE"), ("postgres", "PG")],
    [("kali", "KALI"), ("linux", "LINUX"), ("bash", "BASH"), ("python", "PYTHON"), ("java", "JAVA"),
     ("kotlin", "KOTLIN"), ("docker", "DOCKER"), ("git", "GIT"), ("githubactions", "ACTION"), ("vercel", "VERCEL")],
]
EXCLUDE_LANGS = []  # e.g. ["Jupyter Notebook"] to hide it from WEAPON MASTERY
GAMES = {"tetris": "STAGE 1-1 : BLOCK DROP"}  # any abozanona/pacman-contribution-graph game
# -----------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "profile"
BG, RED, HI, DIM, DARK, WHITE = "#070000", "#ff2020", "#ff6a55", "#7a0a0a", "#1c0303", "#f6e2dc"
LBL = "#c0453a"  # label text
W = 900

FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", ".": "00000 00000 00000 00000 00000 01100 01100",
    "!": "00100 00100 00100 00100 00100 00000 00100", "?": "01110 10001 00001 00010 00100 00000 00100",
    ":": "00000 01100 01100 00000 01100 01100 00000", "*": "00000 00000 00100 01110 00100 00000 00000",
    ">": "01000 00100 00010 00001 00010 00100 01000", "<": "00010 00100 01000 10000 01000 00100 00010",
    "/": "00001 00010 00010 00100 01000 01000 10000", "%": "11001 11010 00010 00100 01000 01011 10011",
    "_": "00000 00000 00000 00000 00000 00000 11111", "+": "00000 00100 00100 11111 00100 00100 00000",
    "(": "00010 00100 01000 01000 01000 00100 00010", ")": "01000 00100 00010 00010 00010 00100 01000",
    ",": "00000 00000 00000 00000 01100 00100 01000", "=": "00000 00000 11111 00000 11111 00000 00000",
    "#": "01010 01010 11111 01010 11111 01010 01010", "'": "00100 00100 01000 00000 00000 00000 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


# ------------------------------- pixel text ----------------------------------
def tw(text, s):
    return max(len(text) * 6 - 1, 0) * s


def grid(text):
    """Lit pixels of text as (col, row) cells; 6 columns per character."""
    for i, ch in enumerate(text.upper()):
        for r, row in enumerate(FONT.get(ch, FONT["?"]).split()):
            for c, v in enumerate(row):
                if v == "1":
                    yield i * 6 + c, r


def sq(x, y, w, h):
    return f"M{x} {y}h{w}v{h}h-{w}z"


def left(text, x, s, anchor):
    return x - tw(text, s) // 2 if anchor == "middle" else x - tw(text, s) if anchor == "end" else x


def T(text, x, y, s, fill, anchor="start", cls="", style=""):
    """Solid pixel text; one rectangle per horizontal run of lit pixels."""
    x = left(text, x, s, anchor)
    cells = sorted(set(grid(text)), key=lambda p: (p[1], p[0]))
    d, i = [], 0
    while i < len(cells):
        c, r = cells[i]
        j = i
        while j + 1 < len(cells) and cells[j + 1] == (cells[j][0] + 1, r):
            j += 1
        d.append(sq(x + c * s, y + r * s, (j - i + 1) * s, s))
        i = j + 1
    attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
    return f'<path d="{"".join(d)}" fill="{fill}"{attrs}/>'


def outline(text, x, y, s, t, edge, fill):
    """Hollow neon letters: edge-coloured pixels with a dark inside, centred on x."""
    x = left(text, x, s, "middle")
    on = set(grid(text))
    outer, inner, corners = [], [], []
    for c, r in on:
        px, py = x + c * s, y + r * s
        outer.append(sq(px, py, s, s))
        l = 0 if (c - 1, r) in on else t
        rt = 0 if (c + 1, r) in on else t
        tp = 0 if (c, r - 1) in on else t
        b = 0 if (c, r + 1) in on else t
        inner.append(sq(px + l, py + tp, s - l - rt, s - tp - b))
        for dc, dr in ((1, 1), (1, -1), (-1, 1), (-1, -1)):  # keep the edge at inside corners
            if (c + dc, r) in on and (c, r + dr) in on and (c + dc, r + dr) not in on:
                corners.append(sq(px + (s - t if dc == 1 else 0), py + (s - t if dr == 1 else 0), t, t))
    return (f'<path d="{"".join(outer)}" fill="{edge}"/><path d="{"".join(inner)}" fill="{fill}"/>'
            f'<path d="{"".join(corners)}" fill="{edge}"/>')


# ------------------------------- panel chrome --------------------------------
CSS = """
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes flicker{0%,18%,22%,26%,53%,57%,100%{opacity:1}20%,24%,55%{opacity:.35}}
@keyframes rise{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0}to{opacity:1}}
@keyframes drift{0%{opacity:0;transform:translate(0,0)}15%{opacity:.9}100%{opacity:0;transform:translate(24px,-140px)}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes cd{0%{opacity:1}10%,100%{opacity:0}}
@keyframes eyes{0%,90%,100%{opacity:1}93%,97%{opacity:.1}}
.blink{animation:blink 1.1s step-end infinite}
.flicker{animation:flicker 5s infinite}
.rise{animation:rise .7s cubic-bezier(.2,1.3,.4,1) both}
.pop{animation:pop .3s both}
.ash{animation:drift linear infinite}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1.6s cubic-bezier(.2,.9,.3,1) both}
.cd{opacity:0;animation:cd 10s step-end infinite}
.eyes{animation:eyes 4s infinite}
"""

DEFS = f"""<defs>
<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.5" result="b"/>
<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="redtone"><feColorMatrix type="matrix" values=".6 .6 .3 0 .06  .12 .12 .06 0 0  .1 .1 .05 0 0  0 0 0 1 0"/></filter>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="#000"/></pattern>
<radialGradient id="vig"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".75"/></radialGradient>
</defs>"""


def ash(w, h, seed):
    """Embers drifting upward."""
    rnd = random.Random(seed)
    out = []
    for _ in range(w * h // 7000):
        sz = rnd.choice([2, 2, 3])
        out.append(f'<rect class="ash" x="{rnd.randrange(10, w - 10)}" y="{rnd.randrange(20, h)}" width="{sz}" height="{sz}" '
                   f'fill="{rnd.choice([RED, RED, HI, DIM, WHITE])}" '
                   f'style="animation-duration:{rnd.uniform(6, 13):.1f}s;animation-delay:-{rnd.uniform(0, 13):.1f}s"/>')
    return "".join(out)


def rules(x1, x2, y):
    return f'<rect x="{x1}" y="{y}" width="{x2 - x1}" height="3" fill="{RED}"/><rect x="{x1}" y="{y + 7}" width="{x2 - x1}" height="1" fill="{DIM}"/>'


def title_bar(title, y=26, s=4):
    t = tw(title, s)
    a, b = (W - t) // 2 - 20, (W + t) // 2 + 20
    mid = y + 7 * s // 2 - 4
    return (f'<g filter="url(#glow)">{rules(40, a, mid)}{rules(b, W - 40, mid)}</g>'
            f'<g class="flicker" filter="url(#glow)">{T(title, W // 2, y, s, RED, "middle")}</g>')


def overlay(w, h):
    """CRT scanlines, vignette, rolling VHS line and a notched pixel frame."""
    return (f'<rect width="{w}" height="{h}" fill="url(#scan)" opacity=".25"/>'
            f'<rect width="{w}" height="{h}" fill="url(#vig)"/>'
            f'<rect width="{w}" height="3" fill="{RED}" opacity=".08"><animate attributeName="y" from="-3" to="{h}" dur="7s" repeatCount="indefinite"/></rect>'
            f'<path d="{sq(8, 4, w - 16, 4)}{sq(8, h - 8, w - 16, 4)}{sq(4, 8, 4, h - 16)}{sq(w - 8, 8, 4, h - 16)}" fill="{RED}" filter="url(#glow)"/>'
            f'<rect x="14" y="14" width="{w - 28}" height="{h - 28}" fill="none" stroke="{DIM}" stroke-width="2"/>')


def svg(h, body, seed=0, title=None, css=""):
    doc = "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{h}" viewBox="0 0 {W} {h}">',
        DEFS, f"<style>{CSS}{css}</style>", f'<rect width="{W}" height="{h}" fill="{BG}"/>', ash(W, h, seed),
        title_bar(title) if title else "", body, overlay(W, h), "</svg>"])
    ET.fromstring(doc)  # self-check: well-formed
    return doc


def blocks(x, y, n, filled, bw, bh, gap, delay0=0.0):
    out = []
    for i in range(n):
        fill, stroke = (RED, HI) if i < filled else (DARK, DIM)
        out.append(f'<rect class="pop" x="{x + i * (bw + gap)}" y="{y}" width="{bw}" height="{bh}" fill="{fill}" stroke="{stroke}" '
                   f'stroke-width="1" style="animation-delay:{delay0 + i * 0.05:.2f}s"/>')
    return f'<g filter="url(#glow)">{"".join(out)}</g>'


# --------------------------------- panels ------------------------------------
def header(d):
    h = 320
    return svg(h, "".join([
        T("1UP", 44, 34, 3, RED, cls="blink"), T(f"{d['contribs']:06d}", 44, 58, 3, WHITE),
        T("HI-SCORE", W // 2, 34, 3, RED, "middle"), T("999999", W // 2, 58, 3, WHITE, "middle"),
        T("CREDIT 0", W - 44, 34, 3, LBL, "end"),
        f'<g filter="url(#glow)">{rules(40, W - 40, 94)}</g>',
        f'<g class="rise"><g class="flicker" filter="url(#glow)">{outline(NAME, W // 2, 114, 14, 3, RED, DARK)}</g></g>',
        f'<g filter="url(#glow)">{rules(40, W - 40, 224)}</g>',
        T(TAGLINE, W // 2, 246, 3, HI, "middle"),
        T("> INSERT COIN <", W // 2, 282, 3, WHITE, "middle", cls="blink"),
    ]), seed=1)


# original 16x16 hooded-hacker sprite with a laptop
SPRITE = [
    "......hhhh......", "....hhHHHHhh....", "...hHHhhhhHHh...", "..hHhhkkkkhhHh..",
    "..hHhksssskhHh..", "..hHhkessekhHh..", "..hHhksssskhHh..", "..hHhhkkkkhhHh..",
    ".hHHhhhhhhhhHHh.", "hHHhhhhhhhhhhHHh", "hHhllllllllllhHh", "hHhllllLLllllhHh",
    "hHhllllllllllhHh", "hhhLLLLLLLLLLhhh", "kkkkkkkkkkkkkkkk", "................",
]
SPRITE_COLORS = {"h": "#3a0808", "H": "#6e1212", "k": "#120202", "s": "#050000", "e": RED, "l": "#4a0909", "L": HI}


def sprite(x, y, s):
    paths = {}
    for r, row in enumerate(SPRITE):
        for c, v in enumerate(row):
            if v != ".":
                paths.setdefault(v, []).append(sq(x + c * s, y + r * s, s, s))
    out = []
    for k, d in paths.items():
        extra = ' class="eyes" filter="url(#glow)"' if k == "e" else ' filter="url(#glow)"' if k == "L" else ""
        out.append(f'<path d="{"".join(d)}" fill="{SPRITE_COLORS[k]}"{extra}/>')
    return "".join(out)


def player(d):
    h = 344
    half = d["contribs"] / 2  # level curve: LVL n needs 2*n^2 contributions this year
    lvl = int(math.sqrt(half))
    prog = (half - lvl * lvl) / ((lvl + 1) ** 2 - lvl * lvl)
    x0, x1 = 300, 450
    body = [
        f'<rect x="48" y="74" width="208" height="208" fill="{DARK}" stroke="{RED}" stroke-width="4" filter="url(#glow)"/>',
        sprite(56, 82, 12),
        f'<rect x="46" y="72" width="46" height="26" fill="{RED}"/>', T("P1", 69, 78, 2, BG, "middle"),
        T("PRESS START", 152, 298, 2, WHITE, "middle", cls="blink"),
        f'<g filter="url(#glow)">{T(NAME, x0, 76, 6, HI)}</g>',
        T(f"LVL {lvl}", W - 44, 90, 3, WHITE, "end"),
        T("CLASS", x0, 138, 2, LBL), T(CLASS, x1, 138, 2, WHITE),
        T("XP", x0, 164, 2, LBL), blocks(x1, 164, 20, round(prog * 20), 17, 14, 3),
    ]
    for i, (label, val) in enumerate(SKILLS):
        y = 194 + i * 26
        body += [T(label, x0, y, 2, LBL), blocks(x1, y, 10, val, 37, 14, 3, 0.4 + i * 0.3)]
    body += [T("SPECIAL", x0, 302, 2, LBL), T(SPECIAL, x1, 302, 2, HI, cls="flicker")]
    return svg(h, "".join(body), seed=2, title="PLAYER 1 SELECT")


def icon(key, x, y, size, idx):
    raw = http(f"https://skillicons.dev/icons?i={key}").decode()
    inner = raw[raw.index(">", raw.index("<svg")) + 1: raw.rindex("</svg>")]
    p = f"i{idx}_"  # icons share gradient ids; prefix them so they don't collide
    inner = re.sub(r'\bid="([^"]+)"', rf'id="{p}\1"', inner)
    inner = re.sub(r"url\(#([^)]+)\)", rf"url(#{p}\1)", inner)
    inner = re.sub(r'href="#([^"]+)"', rf'href="#{p}\1"', inner)
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256">{inner}</svg>'


def inventory():
    slot, gap, pitch = 64, 16, 108
    cols = max(len(r) for r in INVENTORY)
    x0 = (W - (cols * slot + (cols - 1) * gap)) // 2
    h = 76 + len(INVENTORY) * pitch + 14
    body, spots = [], []
    for ri, row in enumerate(INVENTORY):
        for ci, (key, label) in enumerate(row):
            x, y, n = x0 + ci * (slot + gap), 76 + ri * pitch, len(spots)
            spots.append((x - 5, y - 5))
            body.append(f'<g class="pop" style="animation-delay:{n * 0.06:.2f}s">'
                        f'<rect x="{x}" y="{y}" width="{slot}" height="{slot}" fill="{DARK}" stroke="{DIM}" stroke-width="2"/>'
                        f'<g filter="url(#redtone)">{icon(key, x + 8, y + 8, 48, n)}</g>'
                        f'{T(label, x + slot // 2, y + slot + 10, 2, HI, "middle")}</g>')
    # selection cursor hopping across the slots
    frames = "".join(f"{i * 100 / len(spots):.2f}%{{transform:translate({sx}px,{sy}px)}}" for i, (sx, sy) in enumerate(spots))
    css = f"@keyframes cur{{{frames}100%{{transform:translate({spots[-1][0]}px,{spots[-1][1]}px)}}}}"
    body.append(f'<rect width="{slot + 10}" height="{slot + 10}" fill="none" stroke="{WHITE}" stroke-width="3" filter="url(#glow)" '
                f'style="animation:cur {len(spots) * 0.7:.1f}s step-end infinite"/>')
    return svg(h, "".join(body), seed=3, title="INVENTORY", css=css)


LANG_SHORT = {"TypeScript": "TS", "JavaScript": "JS", "Jupyter Notebook": "NOTEBK", "Python": "PYTHON", "Kotlin": "KOTLIN",
              "Java": "JAVA", "HTML": "HTML", "CSS": "CSS", "Shell": "SHELL", "C++": "C++", "C#": "C#"}


LANG_NAME = {"Jupyter Notebook": "Jupyter"}


def highscores(pins):
    pins = sorted(pins, key=lambda p: -p["score"])
    y0, pitch = 112, 42
    h = y0 + len(pins) * pitch + 56
    colors = [WHITE, HI, RED, "#d81a1a", "#b31414", "#8f1010"]
    ranks = ["1ST", "2ND", "3RD", "4TH", "5TH", "6TH"]
    body = [T("RANK", 64, 82, 2, LBL), T("NAME", 184, 82, 2, LBL), T("LANG", 600, 82, 2, LBL), T("SCORE", 836, 82, 2, LBL, "end")]
    for i, p in enumerate(pins):
        y, c = y0 + i * pitch, colors[i]
        name = p["name"].upper()[:18]
        lang = LANG_SHORT.get(p["lang"], (p["lang"] or "-").upper()[:6])
        dots = "".join(sq(x, y + 15, 3, 3) for x in range(184 + tw(name, 3) + 12, 588, 12))
        row = (T(ranks[i], 64, y, 3, c) + T(name, 184, y, 3, c) + f'<path d="{dots}" fill="{DIM}"/>'
               + T(lang, 600, y, 3, c) + T(f"{p['score']:06d}", 836, y, 3, c, "end"))
        glow = ' filter="url(#glow)"' if i == 0 else ""
        inner = f'<g class="flicker">{row}</g>' if i == 0 else row
        body.append(f'<g class="rise" style="animation-delay:{0.2 + i * 0.25:.2f}s"{glow}>{inner}</g>')
    body.append(T("SCORE = MY COMMITS * PINNED REPOS", W // 2, h - 42, 2, LBL, "middle"))
    return svg(h, "".join(body), seed=4, title="HIGH SCORES")


def scoreboard(d):
    tiles = [("CONTRIBS", d["contribs"]), ("COMMITS", d["commits"]), ("PULL REQS", d["prs"]), ("ISSUES", d["issues"]),
             ("STARS", d["stars"]), ("FOLLOWERS", d["followers"]), ("STREAK", d["streak"]), ("BEST STREAK", d["best"])]
    tw_, th, gap = 190, 96, 14
    x0 = (W - (4 * tw_ + 3 * gap)) // 2
    body = []
    for i, (label, val) in enumerate(tiles):
        x, y = x0 + (i % 4) * (tw_ + gap), 76 + (i // 4) * (th + gap)
        body.append(f'<g class="pop" style="animation-delay:{i * 0.12:.2f}s">'
                    f'<rect x="{x}" y="{y}" width="{tw_}" height="{th}" fill="{DARK}" stroke="{DIM}" stroke-width="2"/>'
                    f'{T(label, x + tw_ // 2, y + 16, 2, LBL, "middle")}'
                    f'<g filter="url(#glow)">{T(str(val), x + tw_ // 2, y + 44, 5, HI, "middle")}</g></g>')
    # language mix ("WEAPON MASTERY")
    y = 76 + 2 * (th + gap) + 10
    width = 4 * tw_ + 3 * gap
    total = sum(d["langs"].values()) or 1
    top = d["langs"].most_common(6)
    shades = [RED, "#ffb3a6", "#a81212", HI, "#ff8a3d", "#6e0c0c"]
    bar, legend, x = [], [], x0
    for i, (lang, size) in enumerate(top):
        seg = round(width * size / total) if i < len(top) - 1 else x0 + width - x
        bar.append(f'<rect x="{x}" y="{y + 24}" width="{seg}" height="20" fill="{shades[i]}"/>')
        lx, ly = x0 + (i % 3) * 268, y + 60 + (i // 3) * 24
        legend.append(f'<rect x="{lx}" y="{ly}" width="14" height="14" fill="{shades[i]}"/>'
                      + T(f"{LANG_NAME.get(lang, lang).upper()[:13]} {round(100 * size / total)}%", lx + 22, ly, 2, WHITE))
        x += seg
    body += [T("WEAPON MASTERY", x0, y, 2, LBL),
             f'<rect x="{x0 - 3}" y="{y + 21}" width="{width + 6}" height="26" fill="none" stroke="{DIM}" stroke-width="2"/>',
             f'<g class="grow" filter="url(#glow)">{"".join(bar)}</g>', "".join(legend)]
    return svg(y + 60 + 2 * 24 + 30, "".join(body), seed=5, title="SCOREBOARD")


def stage(title):
    return svg(86, "", seed=6, title=title)


def footer():
    h = 240
    label = "CONTINUE? "
    lx = (W - tw(label + "9", 4)) // 2
    dx = lx + len(label) * 6 * 4
    # countdown 9..0, one digit per second: digit n shows during second 9-n
    digits = "".join(T(str(n), dx, 140, 4, RED, cls="cd", style=f"animation-delay:-{(n + 1) % 10}s") for n in range(10))
    return svg(h, "".join([
        f'<g class="flicker" filter="url(#glow)">{outline("GAME OVER", W // 2, 44, 10, 2, RED, DARK)}</g>',
        T(label, lx, 140, 4, WHITE), f'<g filter="url(#glow)">{digits}</g>',
        T("THANKS FOR PLAYING", W // 2, 192, 2, HI, "middle"),
    ]), seed=7)


# --------------------------------- data --------------------------------------
def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "arcade-profile", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def gql(query, **variables):
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        body = json.dumps({"query": query, "variables": variables}).encode()
        res = json.loads(http("https://api.github.com/graphql", body,
                              {"Authorization": f"bearer {token}", "Content-Type": "application/json"}))
    else:  # local run: reuse the gh CLI login
        args = ["gh", "api", "graphql", "-f", f"query={query}"]
        for k, v in variables.items():
            args += ["-f", f"{k}={v}"]
        res = json.loads(subprocess.run(args, capture_output=True, text=True, check=True).stdout)
    if res.get("errors"):
        sys.exit(f"GraphQL error: {res['errors']}")
    return res["data"]


Q_USER = """query($login:String!){user(login:$login){id followers{totalCount}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false){nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""

Q_PINS = """query($login:String!,$id:ID!){user(login:$login){pinnedItems(first:6,types:REPOSITORY){nodes{
 ... on Repository{name primaryLanguage{name}
  defaultBranchRef{target{... on Commit{history(author:{id:$id}){totalCount}}}}}}}}}"""


def streaks(days):
    best = run = 0
    for n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    cur = 0
    for n in reversed(days[:-1] if days and days[-1] == 0 else days):  # today may not have activity yet
        if not n:
            break
        cur += 1
    return cur, best


def fetch():
    u = gql(Q_USER, login=LOGIN)["user"]
    pins = gql(Q_PINS, login=LOGIN, id=u["id"])["user"]["pinnedItems"]["nodes"]
    cc = u["contributionsCollection"]
    days = [d["contributionCount"] for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    cur, best = streaks(days)
    langs = Counter()
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            if e["node"]["name"] not in EXCLUDE_LANGS:
                langs[e["node"]["name"]] += e["size"]
    return {
        "contribs": cc["contributionCalendar"]["totalContributions"], "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"], "issues": cc["totalIssueContributions"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]), "followers": u["followers"]["totalCount"],
        "streak": cur, "best": best, "langs": langs,
        "pins": [{"name": p["name"], "lang": (p["primaryLanguage"] or {}).get("name"),
                  "score": (((p["defaultBranchRef"] or {}).get("target") or {}).get("history") or {}).get("totalCount", 0)}
                 for p in pins],
    }


# GitHub-dark contribution greens -> red neon
RECOLOR = {"#161b22": "#1a0505", "#0e4429": "#4d0b0b", "#006d32": "#8f1010", "#26a641": "#d41a1a",
           "#39d353": "#ff4a3a", "#8b949e": "#a05a5a", "#0d1117": BG, "#ffffff": "#ffd9d0",
           # falling-block piece colours -> red/amber shades that stay tellable apart
           "#f85149": "#ff2020", "#f0883e": "#ff6a3d", "#56d4dd": "#ffb3a6", "#db61a2": "#c41616",
           "#a371f7": "#ff4f6e", "#e3b341": "#ffa64d", "#ff9bce": "#ff8a8a", "#f0f6fc": "#ffe9e4"}


def recolor_games(src_dir):
    for game in GAMES:
        src = src_dir / f"{game}-contribution-graph-dark.svg"
        if not src.exists():
            print("skip (not generated yet):", src)
            continue
        s = src.read_text()
        for a, b in RECOLOR.items():
            s = re.sub(a, b, s, flags=re.I)
        (OUT / f"{game}.svg").write_text(s)
        print("wrote", OUT / f"{game}.svg")


if __name__ == "__main__":
    assert len(list(grid("I"))) == 11 and streaks([1, 1, 0, 1, 1, 1, 0]) == (3, 3)
    OUT.mkdir(exist_ok=True)
    data = fetch()
    files = {"header.svg": header(data), "player.svg": player(data), "inventory.svg": inventory(),
             "highscores.svg": highscores(data["pins"]), "scoreboard.svg": scoreboard(data), "footer.svg": footer()}
    for i, (game, title) in enumerate(GAMES.items(), 1):
        files[f"stage-{i}.svg"] = stage(title)
    for name, doc in files.items():
        (OUT / name).write_text(doc)
        print(f"wrote {OUT / name} ({len(doc) // 1024} KB)")
    recolor_games(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist")
