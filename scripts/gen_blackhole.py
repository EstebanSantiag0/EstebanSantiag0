#!/usr/bin/env python3
"""Compone assets/blackhole.svg: capas de tinta animadas + estadísticas del perfil.

Las capas (assets/layers/) se pintan en local con art/paint.py. Este script sólo usa
la librería estándar y la CLI `gh`, así que corre tal cual en GitHub Actions.
Todo va incrustado (sin JavaScript ni archivos externos) para funcionar como <img>.

Uso:  python3 scripts/gen_blackhole.py [usuario]
"""
import base64
import json
import math
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "EstebanSantiag0"
ROOT = Path(__file__).resolve().parent.parent
LAYERS = ROOT / "assets" / "layers"
OUT = ROOT / "assets" / "blackhole.svg"

# Orgs cuyos repos cuento como "míos" (proyectos de equipo). Se unen a las públicas de la API.
TEAM_ORGS = {"Utemitas"}

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  organizations(first:20){nodes{login}}
  repositoriesContributedTo(first:100, includeUserRepositories:false, privacy:PUBLIC,
      contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,PULL_REQUEST_REVIEW]){
    nodes{ nameWithOwner stargazerCount owner{login} } }
  repositories(ownerAffiliations:OWNER, privacy:PUBLIC, first:100){
    totalCount nodes{ stargazerCount isFork primaryLanguage{name} } }
  pullRequests{totalCount}
  contributionsCollection{
    totalCommitContributions
    contributionCalendar{totalContributions} }
}}"""


def fetch():
    raw = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"login={USER}"],
        check=True, capture_output=True, text=True,
    ).stdout
    u = json.loads(raw)["data"]["user"]
    own = [r for r in u["repositories"]["nodes"] if not r["isFork"]]
    langs = Counter(r["primaryLanguage"]["name"] for r in own if r["primaryLanguage"])
    cc = u["contributionsCollection"]
    orgs = TEAM_ORGS | {o["login"] for o in u["organizations"]["nodes"]}
    contrib = u["repositoriesContributedTo"]["nodes"]
    team = [r for r in contrib if r["owner"]["login"] in orgs]
    external = [r for r in contrib if r["owner"]["login"] not in orgs]
    return {
        "stars": sum(r["stargazerCount"] for r in own) + sum(r["stargazerCount"] for r in team),
        "ext_stars": sum(r["stargazerCount"] for r in external),
        "repos": u["repositories"]["totalCount"],
        "followers": u["followers"]["totalCount"],
        "prs": u["pullRequests"]["totalCount"],
        "commits": cc["totalCommitContributions"],
        "contribs": cc["contributionCalendar"]["totalContributions"],
        "langs": langs,
    }



# ------------------------------------------------------------------ composición
W, H = 900, 1400
HX, HY = 450, 606                       # agujero negro (igual que en art/paint.py)
GALAXIES = [(655, 190, 150, -32, .74, 210), (446, 1010, 215, 24, .52, 260)]
SILVER = "#e9eefb"


def data(name):
    return "data:image/webp;base64," + base64.b64encode((LAYERS / name).read_bytes()).decode()


class Type:
    """Cormorant Garamond (OFL) convertida a trazos: se ve igual en cualquier equipo."""
    def __init__(self):
        d = json.loads((LAYERS / "glyphs.json").read_text(encoding="utf-8"))
        self.upm, self.g, self.used = d["upm"], d["g"], {}

    def text(self, s, x, y, size, track=0.0, fill=SILVER, op=1.0):
        """texto centrado en x; track = espaciado en em"""
        k = size / self.upm
        s = [c if c in self.g else " " for c in str(s)]
        adv = [self.g[c][0] + track * self.upm for c in s]
        cur, out = -(sum(adv) - track * self.upm) / 2, []
        for c, a in zip(s, adv):
            if self.g[c][1]:
                i = self.used.setdefault(c, f"c{ord(c)}")
                out.append(f'<use href="#{i}" x="{cur:.0f}"/>')
            cur += a
        return (f'<g transform="translate({x} {y}) scale({k:.5f} {-k:.5f})" fill="{fill}" '
                f'opacity="{op}">{"".join(out)}</g>')

    def defs(self):
        return "".join(f'<path id="{i}" d="{self.g[c][1]}"/>' for c, i in self.used.items())


def spark(r, k=.06):
    """destello de cuatro agujas afiladas"""
    q, x = r * k, r * .62
    return f"M0,{-r}L{q:.2f},{-q:.2f}L{x:.2f},0L{q:.2f},{q:.2f}L0,{r}L{-q:.2f},{q:.2f}L{-x:.2f},0L{-q:.2f},{-q:.2f}Z"


def ellipse(rx, ry):
    return f"M{rx},0A{rx},{ry} 0 1 1 {-rx},0A{rx},{ry} 0 1 1 {rx},0"


def infall(phase, n=90, turns=2.6):
    """espiral que cae hacia el horizonte, en el plano del disco"""
    pts = []
    for i in range(n + 1):
        t = i / n
        r = 350 * (1 - t) ** .62 + 62 * t
        a = phase + turns * 2 * math.pi * t ** 1.35
        pts.append(f"{r*math.cos(a):.1f},{r*math.sin(a)*(.30+.25*t):.1f}")
    return "M" + "L".join(pts)


def build(s):
    rnd, ty, o = random.Random(7), Type(), []
    add = o.append
    add(f'<image href="{data("base.webp")}" width="{W}" height="{H}"/>')

    for i, (x, y, r, rot, sy, dur) in enumerate(GALAXIES):
        add(f'<g transform="translate({x} {y}) rotate({rot}) scale(1 {sy})"><g><animateTransform attributeName="transform" '
            f'type="rotate" from="0" to="-360" dur="{dur}s" repeatCount="indefinite"/>'
            f'<image href="{data(f"gal{i}.webp")}" x="{-r}" y="{-r}" width="{2*r}" height="{2*r}"/></g></g>')

    add(f'<g transform="translate({HX} {HY}) rotate(-11) scale(1.28 1)" opacity=".7"><g><animateTransform attributeName="transform" '
        f'type="rotate" from="0" to="360" dur="150s" repeatCount="indefinite"/>'
        f'<image href="{data("swirl.webp")}" x="-250" y="-250" width="500" height="500"/></g></g>')

    # disco: fundido continuo entre cuadros del trazado de rayos
    frames = sorted(LAYERS.glob("hole*.webp"))
    n, T = len(frames), 10.8
    add('<g style="isolation:isolate">')
    for i, f in enumerate(frames):
        if i == 0:
            kt, v = [0, 1 / n, 1 - 1 / n, 1], "1;0;0;1"
        else:
            kt, v = [0, (i - 1) / n, i / n, (i + 1) / n, 1], "0;0;1;0;0"
            if i == 1: kt, v = kt[1:], "0;1;0;0"
            if i == n - 1: kt, v = kt[:-1], "0;0;1;0"
        add(f'<image href="{data(f.name)}" x="{HX-420}" y="{HY-235}" width="840" height="470" opacity="{int(i == 0)}" '
            f'style="mix-blend-mode:plus-lighter"><animate attributeName="opacity" values="{v}" '
            f'keyTimes="{";".join(f"{k:.5f}" for k in kt)}" dur="{T}s" repeatCount="indefinite"/></image>')
    add('</g>')

    # astros y destellos de luz recorriendo las órbitas dibujadas
    for x, y, rot, rx, ry, r, dur, ph in [(HX, HY, -11, 408, 128, 7.5, 64, .05), (HX, HY, -11, 408, 128, 4.2, 64, .46),
                                          (HX + 8, HY - 4, 14, 330, 208, 5, 88, .3), (HX, HY, 0, 262, 262, 3.6, 120, .62),
                                          (205, 190, 28, 92, 34, 5, 38, .4)]:
        p = ellipse(rx, ry)
        add(f'<g transform="translate({x} {y}) rotate({rot})"><g><animateMotion dur="{dur}s" begin="{-ph*dur:.1f}s" '
            f'repeatCount="indefinite" path="{p}"/><circle r="{r}" fill="#050a1c"/><circle r="{r}" fill="url(#orb)" '
            f'stroke="{SILVER}" stroke-width=".6" stroke-opacity=".7"/></g></g>')
    for x, y, rot, rx, ry, dur in [(HX, HY, -11, 408, 128, 17), (HX + 8, HY - 4, 14, 330, 208, 23), (450, 1226, 0, 92, 92, 14), (205, 190, 28, 92, 34, 11)]:
        add(f'<path transform="translate({x} {y}) rotate({rot})" d="{ellipse(rx, ry)}" pathLength="100" fill="none" stroke="#fff" '
            f'stroke-width="1.5" stroke-linecap="round" stroke-dasharray="5 95" opacity=".75"><animate attributeName="stroke-dashoffset" '
            f'from="100" to="0" dur="{dur}s" repeatCount="indefinite"/></path>')

    # una chispa por cada estrella recibida: cae en espiral al horizonte
    k = min(s["stars"], 24)
    for i in range(k):
        d = 19 + 3.1 * (i % 4)
        tm = f'dur="{d:.1f}s" begin="{-d*i/k:.1f}s" repeatCount="indefinite"'
        add(f'<g transform="translate({HX} {HY}) rotate(-11)"><g opacity="0"><animateMotion {tm} path="{infall(i*2.4)}"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.08;.86;1" {tm}/><circle r="9" fill="url(#glow)"/>'
            f'<path d="{spark(12, .09)}" fill="#fff"><animateTransform attributeName="transform" type="scale" values="1.1;.9;.25" {tm}/></path></g></g>')

    # centelleo
    for x, y, r, d in [(450, 318, 92, 5.5), (450, 811, 34, 7), (450, 196, 30, 6), (450, 916, 26, 8), (92, 742, 25, 6.5), (450, 716, 18, 5)]:
        add(f'<g transform="translate({x} {y})"><circle r="{min(r*.55, 34):.0f}" fill="url(#glow)"><animate attributeName="opacity" '
            f'values=".15;.8;.15" dur="{d}s" repeatCount="indefinite"/></circle><path d="{spark(r, .02 if r > 50 else .045)}" fill="#fff">'
            f'<animate attributeName="opacity" values="0;.85;0" dur="{d}s" repeatCount="indefinite"/></path></g>')
    for _ in range(46):
        x, y, r, d = rnd.uniform(20, W - 20), rnd.uniform(20, H - 90), rnd.choice([2.5, 3, 3.5, 5, 7]), rnd.uniform(3, 8)
        if math.hypot(x - HX, y - HY) < 75: continue
        add(f'<path transform="translate({x:.0f} {y:.0f})" d="{spark(r, .1)}" fill="#fff" opacity="0"><animate attributeName="opacity" '
            f'values="0;.9;0" dur="{d:.1f}s" begin="{-rnd.uniform(0, d):.1f}s" repeatCount="indefinite"/></path>')

    # estadísticas
    cols = [(152, [(s["stars"], "ESTRELLAS RECIBIDAS", "mis repos y de equipo"), (s["repos"], "REPOS PÚBLICOS", ""), (s["followers"], "SEGUIDORES", "")]),
            (748, [(s["commits"], "COMMITS", "último año"), (s["ext_stars"], "ESTRELLAS EN PROYECTOS", "ajenos donde contribuí"), (s["prs"], "PULL REQUESTS", "")])]
    for x, rows in cols:
        for i, (v, label, sub) in enumerate(rows):
            y = 1120 + i * 84
            add(ty.text(v, x, y, 44, .02, "#ffffff")); add(ty.text(label, x, y + 19, 12.5, .2, "#c9d3ee"))
            if sub: add(ty.text(sub, x, y + 34, 13, .04, "#8e9cc6"))
    total = sum(s["langs"].values()) or 1
    top = s["langs"].most_common(5)
    line = "   ·   ".join(f"{a} {round(100*c/total)}%" for a, c in top)
    add(ty.text("LENGUAJES POR REPO", 450, 1354, 10.5, .28, "#8e9cc6")); add(ty.text(line, 450, 1376, 16, .06, "#d5ddf3"))

    label = (f'Grabado animado de un agujero negro, galaxias y lunas con las estadísticas de {USER}: {s["stars"]} estrellas recibidas, '
             f'{s["repos"]} repos públicos, {s["commits"]} commits en el último año')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
            f'<defs><clipPath id="card"><rect width="{W}" height="{H}" rx="10"/></clipPath>'
            '<radialGradient id="orb" cx=".32" cy=".28" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#9fb0d8"/>'
            '<stop offset=".8" stop-color="#141c3c"/><stop offset="1" stop-color="#0a1028"/></radialGradient>'
            '<radialGradient id="glow"><stop offset="0" stop-color="#eaf0ff" stop-opacity=".75"/><stop offset=".3" stop-color="#b9c9f5" stop-opacity=".25"/>'
            f'<stop offset="1" stop-color="#b9c9f5" stop-opacity="0"/></radialGradient>{ty.defs()}</defs>'
            f'<g clip-path="url(#card)">' + "\n".join(o) + '</g></svg>\n')


if __name__ == "__main__":
    stats = fetch()
    OUT.write_text(build(stats), encoding="utf-8")
    print(f"escrito {OUT} ({OUT.stat().st_size // 1024} KB)")
    print({k: v for k, v in stats.items() if k != "langs"}, dict(stats["langs"]))
