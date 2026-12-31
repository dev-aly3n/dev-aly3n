#!/usr/bin/env python3
"""Regenerate assets/hero-{dark,light}.svg and assets/card-*-{dark,light}.svg.

Not run by CI: these only change when a role or project changes, so run it by
hand after editing SLIDES or CARDS, then run gen_stats.py's README sync (or
wait for the nightly job) to refresh the ?v= tags.

Everything is drawn here from scratch. The SVGs are self-contained: no
scripts, no external files, no web fonts. Motion is CSS and SMIL, which both
run inside an <img>, and is switched off for prefers-reduced-motion.
"""
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parents[1] / "assets"
LAND = json.loads((HERE / "land_dots.json").read_text())

SANS = ("-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,"
        "'Helvetica Neue',Arial,sans-serif")
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

# One family of colour on purpose: steel blue, silver and white. "blue" is the
# only accent; the other names are its darker and lighter relatives.
DARK = dict(name="dark", bg1="#111927", bg2="#0b0f16", stroke="#253044", text="#f1f5fa",
            muted="#97a4b7", faint="#566276", panel="#151d2b", panel2="#212c3e",
            land="#8fa9c9", star="#c3cfde", glow=0.13, back=0.16,
            blue="#5f9be6", purple="#3c608f", pink="#9fb1c8", gold="#dde6f1",
            teal="#7e93af", green="#3b78c4")
LIGHT = dict(name="light", bg1="#ffffff", bg2="#eef2f7", stroke="#d3dbe6", text="#121b29",
             muted="#54627a", faint="#97a4b7", panel="#ffffff", panel2="#dfe6ef",
             land="#5d7ba3", star="#b4c1d3", glow=0.12, back=0.16,
             blue="#1f62b5", purple="#3f5d85", pink="#8398b4", gold="#2b3c55",
             teal="#5a6f8e", green="#2f73c4")

# ------------------------------------------------------------------ header

SLIDES = [
    ("Complete products", "From the interface to the servers"),
    ("Cross-chain DeFi", "Solidity / viem / LayerZero"),
    ("AI platforms", "Python / FastAPI / WebRTC"),
    ("Web, mobile and 3D", "React / React Native / Three.js"),
]
SLIDE_S = 4.0

SPIN = 60.0          # seconds per turn of the globe
FACING = 25.0        # longitude facing the viewer when the image loads
GX, GY, GR = 925, 228, 172
HOME = (24.6, 55.0)  # Dubai
CITIES = [HOME, (46.8, 8.2), (42.8, 12.6), (51.5, -0.12), (37.77, -122.42)]


def _phase(lon):
    """How far through its turn a point is at t=0. 0 = left edge, .25 = centre."""
    return ((lon - FACING + 90) / 360) % 1


def _globe(p):
    out = []
    for lat, lons in LAND.items():
        la = math.radians(float(lat))
        r, y = GR * math.cos(la), -GR * math.sin(la)
        dots = "".join(f'<circle r="2.1" style="animation-delay:-{_phase(lo) * SPIN:.1f}s"/>' for lo in lons)
        out.append(f'<g class="row" style="--r:{r:.1f}px" transform="translate(0 {y:.1f})">{dots}</g>')
    pins = []
    for i, (lat, lon) in enumerate(CITIES):
        la = math.radians(lat)
        r, y, d = GR * math.cos(la), -GR * math.sin(la), _phase(lon) * SPIN
        c = p["gold"] if i == 0 else p["blue"]
        pins.append(f'<g class="pin" style="--r:{r:.1f}px" transform="translate(0 {y:.1f})">'
                    f'<g style="animation-delay:-{d:.1f}s"><circle r="10" fill="{c}" opacity=".25"/>'
                    f'<circle r="4.6" fill="{c}"/></g></g>')
    return "".join(out), "".join(pins) + _arcs(p)


def _arcs(p):
    """Great-circle hops from Dubai, re-projected through one full turn."""
    def vec(lat, lon):
        a, b = math.radians(lat), math.radians(lon)
        return math.cos(a) * math.sin(b), math.sin(a), math.cos(a) * math.cos(b)

    out, frames, n = [], 60, 14
    for i, city in enumerate(CITIES[1:]):
        a, b = vec(*HOME), vec(*city)
        om = math.acos(sum(x * y for x, y in zip(a, b)))
        lift = 0.10 + 0.13 * om
        pts = []
        for k in range(n + 1):
            t = k / n
            w1, w2 = math.sin((1 - t) * om) / math.sin(om), math.sin(t * om) / math.sin(om)
            h = 1 + lift * math.sin(math.pi * t)
            pts.append([(w1 * u + w2 * v) * h for u, v in zip(a, b)])
        ds, ops = [], []
        for f in range(frames + 1):
            th = math.radians(360 * f / frames - FACING)
            pr, depth = [], []
            for x, y, z in pts:
                pr.append((x * math.cos(th) + z * math.sin(th), y))
                depth.append(z * math.cos(th) - x * math.sin(th))
            ds.append("M" + "L".join(f"{GR * u:.0f} {-GR * v:.0f}" for u, v in pr))
            # an arc is only shown while its whole length is on the near side
            ops.append(f"{max(0, min(1, (min(depth) + 0.05) / 0.25)):.2f}")
        anim = (f'<animate attributeName="d" dur="{SPIN:g}s" repeatCount="indefinite" values="{";".join(ds)}"/>'
                f'<animate attributeName="opacity" dur="{SPIN:g}s" repeatCount="indefinite" values="{";".join(ops)}"/>')
        out.append(f'<path class="arc" d="{ds[0]}" opacity="{ops[0]}" pathLength="100" '
                   f'style="animation-delay:-{i * 0.9:.1f}s">{anim}</path>')
    return "".join(out)


def hero(p):
    dots, pins = _globe(p)
    total = SLIDE_S * len(SLIDES)
    share = 100 / len(SLIDES)
    slides, ticks = [], []
    for i, (head, sub) in enumerate(SLIDES):
        # The first slide starts already visible, so a still render is never blank.
        delay = i * SLIDE_S - total - 0.4
        slides.append(f'<g class="slide{" first" if i == 0 else ""}" style="animation-delay:{delay:.1f}s">'
                      f'<text x="70" y="292" font-size="42" font-weight="700" fill="{p["blue"]}" font-family="{SANS}">{head}</text>'
                      f'<text x="71" y="336" font-size="24" fill="{p["muted"]}" font-family="{MONO}">{sub}</text></g>')
        ticks.append(f'<rect x="{71 + i * 58}" y="386" width="44" height="4" rx="2" fill="{p["faint"]}" opacity=".45"/>'
                     f'<rect class="slide{" first" if i == 0 else ""}" style="animation-delay:{delay:.1f}s" '
                     f'x="{71 + i * 58}" y="386" width="44" height="4" rx="2" fill="{p["blue"]}"/>')
    stars = "".join(
        f'<circle class="star" cx="{(i * 397 + 53) % 1200}" cy="{(i * 211 + 31) % 460}" r="{1 + i % 3 * .5}" '
        f'style="animation-delay:-{i * .7:.1f}s"/>' for i in range(34))
    alt = ("Aly Mohamadi, CTO at a stealth startup in Dubai. " +
           " ".join(f"{h}: {s}." for h, s in SLIDES))
    ring = f'<ellipse rx="{GR + 74}" ry="54" fill="none" stroke="url(#orbit)" stroke-width="2.5"'
    orbit = f"M{-GR - 74} 0A{GR + 74} 54 0 0 0 {GR + 74} 0A{GR + 74} 54 0 0 0 {-GR - 74} 0"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460" width="1200" height="460" role="img" aria-label="{alt}">
  <title>{alt}</title>
  <style>
    .row circle {{ fill:{p["land"]}; animation:x {SPIN:g}s cubic-bezier(.3642,0,.6358,1) infinite, side {SPIN:g}s step-end infinite }}
    .pin > g {{ animation:x {SPIN:g}s cubic-bezier(.3642,0,.6358,1) infinite, front {SPIN:g}s step-end infinite }}
    .arc {{ fill:none; stroke:{p["gold"]}; stroke-width:2.6; stroke-linecap:round; stroke-dasharray:34 66; animation:run 3.6s linear infinite }}
    .slide {{ opacity:0; animation:slide {total:g}s linear infinite }}
    .star {{ fill:{p["star"]}; opacity:.55; animation:tw 5s ease-in-out infinite }}
    @keyframes x {{ 0%,100% {{ transform:translateX(calc(var(--r) * -1)) }} 50% {{ transform:translateX(var(--r)) }} }}
    @keyframes side {{ 0% {{ opacity:.95 }} 50%,100% {{ opacity:{p["back"]} }} }}
    @keyframes front {{ 0% {{ opacity:1 }} 50%,100% {{ opacity:0 }} }}
    @keyframes run {{ from {{ stroke-dashoffset:100 }} to {{ stroke-dashoffset:0 }} }}
    @keyframes slide {{ 0% {{ opacity:0 }} 2%,{share - 2:g}% {{ opacity:1 }} {share:g}%,100% {{ opacity:0 }} }}
    @keyframes tw {{ 50% {{ opacity:.12 }} }}
    @media (prefers-reduced-motion:reduce) {{
      .row circle, .pin > g {{ animation-play-state:paused }}
      .arc, .coin {{ display:none }}
      .slide, .star {{ animation:none }}
      .slide.first {{ opacity:1 }}
    }}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{p["bg1"]}"/><stop offset="1" stop-color="{p["bg2"]}"/></linearGradient>
    <linearGradient id="orbit"><stop offset="0" stop-color="{p["blue"]}"/><stop offset=".5" stop-color="{p["purple"]}"/><stop offset="1" stop-color="{p["pink"]}"/></linearGradient>
    <radialGradient id="halo"><stop offset=".5" stop-color="{p["blue"]}" stop-opacity="{p["glow"]}"/><stop offset="1" stop-color="{p["blue"]}" stop-opacity="0"/></radialGradient>
    <radialGradient id="ball" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="{p["blue"]}" stop-opacity=".30"/><stop offset=".6" stop-color="{p["purple"]}" stop-opacity=".12"/><stop offset="1" stop-color="{p["blue"]}" stop-opacity=".22"/></radialGradient>
    <clipPath id="card"><rect width="1200" height="460" rx="18"/></clipPath>
    <clipPath id="far"><rect x="-300" y="-80" width="600" height="80"/></clipPath>
    <clipPath id="near"><rect x="-300" y="0" width="600" height="80"/></clipPath>
  </defs>
  <g clip-path="url(#card)">
    <rect width="1200" height="460" fill="url(#bg)"/>
    {stars}
    <g transform="translate({GX} {GY}) rotate(-14)">
      <circle r="{GR + 95}" fill="url(#halo)"/>
      {ring} opacity=".45" clip-path="url(#far)"/>
      <circle r="{GR}" fill="{p["bg2"]}"/>
      <circle r="{GR}" fill="url(#ball)" stroke="{p["blue"]}" stroke-opacity=".45" stroke-width="1.5"/>
      <g>{dots}</g>
      <g>{pins}</g>
      {ring} clip-path="url(#near)"/>
      <g class="coin"><g><circle r="13" fill="{p["gold"]}" opacity=".25"/><circle r="7" fill="{p["gold"]}"/><animateMotion dur="9s" repeatCount="indefinite" path="{orbit}"/><animate attributeName="opacity" dur="9s" repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;.05;.45;.5;1"/></g></g>
    </g>
    <text x="71" y="98" font-size="21" font-weight="600" letter-spacing="3" fill="{p["teal"]}" font-family="{MONO}">DUBAI / CTO, STEALTH STARTUP</text>
    <text x="66" y="198" font-size="88" font-weight="800" letter-spacing="-3" fill="{p["text"]}" font-family="{SANS}">Aly Mohamadi<tspan fill="{p["blue"]}">.</tspan></text>
    {"".join(slides)}
    {"".join(ticks)}
  </g>
  <rect x=".75" y=".75" width="1198.5" height="458.5" rx="18" fill="none" stroke="{p["stroke"]}" stroke-width="1.5"/>
</svg>
'''


# ------------------------------------------------------------------- cards
# Each drawing fills x 0-800, y 60-300 and returns (css, svg).

def art_aipager(p, c):
    """A terminal and a phone on one rope: ask, tap Allow, carry on."""
    css = '''
    .ask{animation:ask 8s infinite} .ok{animation:ok 8s infinite} .done{animation:done 8s infinite}
    @keyframes ask{0%,22%{opacity:0;transform:translateY(10px)}26%,94%{opacity:1;transform:none}98%,100%{opacity:0;transform:none}}
    @keyframes ok{0%,42%{opacity:0}46%,94%{opacity:1}98%,100%{opacity:0}}
    @keyframes done{0%,64%{opacity:0}68%,94%{opacity:1}98%,100%{opacity:0}}
    @media (prefers-reduced-motion:reduce){.ask,.ok,.done{animation:none}}'''
    rope = "M392 196C450 268 470 108 548 176"
    svg = f'''
    <rect x="106" y="82" width="286" height="196" rx="14" fill="{p["panel"]}" stroke="{p["stroke"]}" stroke-width="2"/>
    <path d="M106 114H392" stroke="{p["stroke"]}" stroke-width="2"/>
    <circle cx="126" cy="98" r="5" fill="{p["faint"]}"/><circle cx="143" cy="98" r="5" fill="{p["faint"]}"/><circle cx="160" cy="98" r="5" fill="{p["faint"]}"/>
    <g font-family="{MONO}" font-size="18">
      <text x="126" y="146" fill="{p["muted"]}"><tspan fill="{c}">&gt;</tspan> fix the tests</text>
      <text x="126" y="180" fill="{p["text"]}">Run <tspan fill="{p["gold"]}">npm test</tspan>?</text>
      <g class="done"><text x="126" y="214" fill="{p["green"]}">allowed by phone</text><text x="126" y="248" fill="{p["green"]}">42 tests passed</text></g>
    </g>
    <path d="{rope}" fill="none" stroke="{c}" stroke-width="12" opacity=".16" stroke-linecap="round"/>
    <path d="{rope}" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round"/>
    <circle r="8" fill="{p["text"]}" class="mv"><animateMotion dur="8s" repeatCount="indefinite" path="{rope}" calcMode="linear" keyPoints="0;0;1;1;0;0" keyTimes="0;.12;.23;.50;.64;1"/></circle>
    <rect x="548" y="62" width="150" height="234" rx="24" fill="{p["panel"]}" stroke="{c}" stroke-width="3"/>
    <rect x="601" y="73" width="44" height="7" rx="3.5" fill="{p["stroke"]}"/>
    <rect x="564" y="98" width="84" height="26" rx="10" fill="{p["panel2"]}"/><rect x="576" y="108" width="56" height="6" rx="3" fill="{p["muted"]}"/>
    <rect x="606" y="134" width="76" height="26" rx="10" fill="{c}" opacity=".85"/><rect x="618" y="144" width="48" height="6" rx="3" fill="#fff"/>
    <g class="ask"><rect x="564" y="172" width="118" height="100" rx="12" fill="{p["panel2"]}"/>
      <text x="578" y="196" font-size="15" font-family="{MONO}" fill="{p["text"]}">npm test?</text>
      <rect x="576" y="208" width="94" height="25" rx="7" fill="none" stroke="{p["green"]}" stroke-width="1.5"/>
      <g class="ok"><rect x="576" y="208" width="94" height="25" rx="7" fill="{p["green"]}"/></g>
      <text x="623" y="226" font-size="15" font-weight="600" text-anchor="middle" font-family="{SANS}" fill="{p["text"]}">Allow</text>
      <text x="623" y="256" font-size="15" text-anchor="middle" font-family="{SANS}" fill="{p["muted"]}">Deny</text></g>'''
    return css, svg


def _slab(x, y, w, h, t, top, side1, side2, op=1.0):
    return (f'<g opacity="{op}"><path d="M{x - w} {y}L{x} {y + h}V{y + h + t}L{x - w} {y + t}Z" fill="{side1}"/>'
            f'<path d="M{x + w} {y}L{x} {y + h}V{y + h + t}L{x + w} {y + t}Z" fill="{side2}"/>'
            f'<path d="M{x} {y - h}L{x + w} {y}L{x} {y + h}L{x - w} {y}Z" fill="{top}"/></g>')


def art_ilayer(p, c):
    """A token leaves one chain, crosses the layers, lands on another."""
    css = '''
    .lay{animation:lay 4s ease-in-out infinite} @keyframes lay{50%{transform:translateY(-7px)}}
    .hit{transform-box:fill-box;transform-origin:center;animation:hit 4s infinite}
    @keyframes hit{0%,78%{opacity:0;transform:scale(.3)}82%{opacity:.9}100%{opacity:0;transform:scale(1.5)}}
    @media (prefers-reduced-motion:reduce){.lay,.hit{animation:none}.hit{opacity:0}}'''
    path = "M176 186C240 60 330 70 400 150C470 230 560 60 624 186"
    layers = "".join(
        f'<g class="lay" style="animation-delay:-{i * .5}s">' +
        _slab(400, 236 - i * 42, 112, 40, 9, col, p["purple"], p["blue"], .92) + "</g>"
        for i, col in enumerate((p["blue"], p["purple"], p["pink"])))
    svg = f'''
    {_slab(176, 226, 86, 34, 26, p["panel2"], p["stroke"], p["stroke"])}
    <path d="M176 208L222 226L176 244L130 226Z" fill="none" stroke="{p["blue"]}" stroke-width="3"/>
    {_slab(624, 226, 86, 34, 26, p["panel2"], p["stroke"], p["stroke"])}
    <path d="M624 208L670 226L624 244L578 226Z" fill="none" stroke="{p["pink"]}" stroke-width="3"/>
    <ellipse class="hit" cx="624" cy="226" rx="70" ry="28" fill="none" stroke="{p["gold"]}" stroke-width="4"/>
    {layers}
    <path d="{path}" fill="none" stroke="{p["gold"]}" stroke-width="2.5" stroke-dasharray="3 10" stroke-linecap="round" opacity=".75"/>
    <g class="mv"><circle r="22" fill="{p["gold"]}" opacity=".22"/><circle r="13" fill="{p["gold"]}"/><circle r="7" fill="none" stroke="{p["bg1"]}" stroke-width="2.5"/>
      <animateMotion dur="4s" repeatCount="indefinite" path="{path}" calcMode="spline" keyPoints="0;0;1;1" keyTimes="0;.08;.78;1" keySplines="0 0 1 1;.4 0 .5 1;0 0 1 1"/></g>'''
    return css, svg


def art_xoul(p, c):
    """A character on a voice call: it blinks, the line moves."""
    css = '''
    .bar{transform-box:fill-box;transform-origin:center;animation:bar 1.5s ease-in-out infinite}
    @keyframes bar{0%,100%{transform:scaleY(.28)}50%{transform:scaleY(1)}}
    .eye{transform-box:fill-box;transform-origin:center;animation:eye 4.6s infinite} @keyframes eye{0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(.08)}}
    .rg{transform-box:fill-box;transform-origin:center;animation:rg 3.6s ease-out infinite} @keyframes rg{0%{transform:scale(.72);opacity:.8}100%{transform:scale(1.25);opacity:0}}
    .mouth{transform-box:fill-box;transform-origin:center;animation:bar .7s ease-in-out infinite}
    @media (prefers-reduced-motion:reduce){.bar,.eye,.rg,.mouth{animation:none}}'''
    bars = ""
    for side in (-1, 1):
        for i in range(9):
            h = 34 + 92 * abs(math.sin(i * 1.27 + .9)) * (1 - i / 13)
            x = 400 + side * (128 + i * 25)
            bars += (f'<rect class="bar" x="{x - 5}" y="{180 - h / 2:.0f}" width="10" height="{h:.0f}" rx="5" '
                     f'fill="url(#wave)" opacity="{1 - i * .08:.2f}" style="animation-delay:-{(i * .37) % 1.5:.2f}s"/>')
    svg = f'''
    <defs><linearGradient id="wave" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c}"/><stop offset="1" stop-color="{p["purple"]}"/></linearGradient>
    <radialGradient id="orb" cx=".35" cy=".28" r=".85"><stop offset="0" stop-color="#f1f6fc"/><stop offset=".35" stop-color="{c}"/><stop offset="1" stop-color="{p["purple"]}"/></radialGradient></defs>
    <circle class="rg" cx="400" cy="180" r="104" fill="none" stroke="{c}" stroke-width="3"/>
    <circle class="rg" cx="400" cy="180" r="104" fill="none" stroke="{p["purple"]}" stroke-width="3" style="animation-delay:-1.8s"/>
    {bars}
    <circle cx="400" cy="180" r="78" fill="url(#orb)"/>
    <ellipse cx="372" cy="132" rx="24" ry="11" fill="#fff" opacity=".45" transform="rotate(-24 372 132)"/>
    <ellipse class="eye" cx="374" cy="174" rx="8" ry="13" fill="#0b1226"/><ellipse class="eye" cx="426" cy="174" rx="8" ry="13" fill="#0b1226"/>
    <ellipse class="mouth" cx="400" cy="208" rx="14" ry="10" fill="#0b1226"/>'''
    return css, svg


def art_kylix(p, c):
    """A kylix is a Greek drinking cup; this one holds liquidity."""
    css = '''
    .drop{animation:drop 3.6s cubic-bezier(.5,0,.9,.6) infinite} @keyframes drop{0%{transform:translateY(-96px);opacity:0}12%{opacity:1}62%{transform:none;opacity:1}66%,100%{transform:translateY(12px);opacity:0}}
    .rip{transform-box:fill-box;transform-origin:center;animation:rip 3.6s infinite} @keyframes rip{0%,60%{transform:scale(.1);opacity:0}64%{opacity:.9}100%{transform:scale(1);opacity:0}}
    @media (prefers-reduced-motion:reduce){.drop,.rip{animation:none}.rip{opacity:0}}'''
    drops = "".join(
        f'<g transform="translate({x} 146)"><g class="drop" style="animation-delay:-{d}s"><circle r="13" fill="{col}"/>'
        f'<circle r="7" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="2.5"/></g></g>'
        for x, d, col in ((352, 0, p["gold"]), (404, 1.2, p["teal"]), (452, 2.4, p["purple"])))
    rips = "".join(f'<ellipse class="rip" cx="{x}" cy="147" rx="46" ry="9" fill="none" stroke="#fff" stroke-width="2.5" style="animation-delay:-{d}s"/>'
                   for x, d in ((352, 0), (404, 1.2), (452, 2.4)))
    svg = f'''
    <defs><linearGradient id="cup" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{p["purple"]}"/><stop offset=".55" stop-color="{c}"/><stop offset="1" stop-color="{p["gold"]}"/></linearGradient>
    <linearGradient id="liq"><stop offset="0" stop-color="{p["teal"]}"/><stop offset="1" stop-color="{p["blue"]}"/></linearGradient></defs>
    <path d="M262 160C196 130 168 156 188 182C206 204 252 206 286 196" fill="none" stroke="url(#cup)" stroke-width="13" stroke-linecap="round"/>
    <path d="M538 160C604 130 632 156 612 182C594 204 548 206 514 196" fill="none" stroke="url(#cup)" stroke-width="13" stroke-linecap="round"/>
    <path d="M250 142C256 214 336 238 400 238C464 238 544 214 550 142Z" fill="url(#cup)"/>
    <path d="M290 204C330 220 470 220 510 204" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="3" stroke-dasharray="14 8"/>
    <path d="M388 236H412L418 276H382Z" fill="{c}"/><ellipse cx="400" cy="282" rx="76" ry="13" fill="url(#cup)"/>
    <ellipse cx="400" cy="142" rx="150" ry="28" fill="{p["bg2"]}" stroke="url(#cup)" stroke-width="7"/>
    <ellipse cx="400" cy="147" rx="134" ry="20" fill="url(#liq)"/>
    {rips}{drops}'''
    return css, svg


def art_4pitch(p, c):
    """A flat deck on the left, the same startup alive on the right."""
    css = '''
    .grow{transform-box:fill-box;transform-origin:bottom;animation:grow 5s ease-in-out infinite} @keyframes grow{0%,100%{transform:scaleY(.45)}50%{transform:scaleY(1)}}
    .line{stroke-dasharray:100;animation:line 5s ease-in-out infinite} @keyframes line{0%{stroke-dashoffset:100}55%,90%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}
    .live{animation:live 1.6s infinite} @keyframes live{50%{opacity:.25}}
    .ch{animation:ch 1.8s infinite} @keyframes ch{0%,100%{opacity:.2}40%{opacity:1}}
    @media (prefers-reduced-motion:reduce){.grow,.line,.live,.ch{animation:none}}'''
    slides = "".join(
        f'<g transform="translate({118 + i * 16} {116 - i * 15}) rotate({-7 + i * 3} 100 70)"><rect width="204" height="138" rx="10" fill="{p["panel"]}" stroke="{p["stroke"]}" stroke-width="2"/>'
        f'<rect x="20" y="24" width="92" height="12" rx="6" fill="{p["faint"]}"/><rect x="20" y="54" width="150" height="7" rx="3.5" fill="{p["panel2"]}"/>'
        f'<rect x="20" y="72" width="130" height="7" rx="3.5" fill="{p["panel2"]}"/><rect x="20" y="90" width="142" height="7" rx="3.5" fill="{p["panel2"]}"/></g>'
        for i in range(3))
    chev = "".join(f'<path class="ch" style="animation-delay:{i * .25}s" d="M{392 + i * 20} 164l14 16-14 16" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>' for i in range(3))
    bars = "".join(f'<rect class="grow" x="{510 + i * 27}" y="{270 - h}" width="17" height="{h}" rx="4" fill="{col}" style="animation-delay:-{i * .45}s"/>'
                   for i, (h, col) in enumerate(((34, p["blue"]), (46, p["purple"]), (40, p["blue"]), (58, p["purple"]), (52, p["blue"]), (72, c))))
    svg = f'''{slides}{chev}
    <rect x="482" y="66" width="206" height="222" rx="18" fill="{p["panel"]}" stroke="{c}" stroke-width="3"/>
    <circle cx="522" cy="106" r="20" fill="{c}"/><path d="M513 114V98l18 8Z" fill="{p["bg1"]}" transform="translate(1 0)"/>
    <rect x="554" y="92" width="76" height="11" rx="5.5" fill="{p["text"]}"/><rect x="554" y="112" width="52" height="7" rx="3.5" fill="{p["faint"]}"/>
    <circle class="live" cx="662" cy="98" r="7" fill="{p["green"]}"/>
    {bars}
    <path class="line" pathLength="100" d="M508 196L540 178L568 186L600 160L630 168L664 140" fill="none" stroke="{p["green"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'''
    return css, svg


def art_spila(p, c):
    """A team building one interface together."""
    css = '''
    .b{animation:b 9s ease-in-out infinite} @keyframes b{0%,6%{opacity:0;transform:translateY(18px)}14%,92%{opacity:1;transform:none}100%{opacity:0;transform:none}}
    .c1{animation:c1 9s ease-in-out infinite} .c2{animation:c2 9s ease-in-out infinite} .c3{animation:c3 9s ease-in-out infinite}
    @keyframes c1{0%,100%{transform:translate(-50px,60px)}14%,40%{transform:none}70%{transform:translate(60px,46px)}}
    @keyframes c2{0%,100%{transform:translate(90px,-30px)}28%,52%{transform:none}76%{transform:translate(34px,-44px)}}
    @keyframes c3{0%,100%{transform:translate(70px,40px)}40%,66%{transform:none}84%{transform:translate(-60px,-24px)}}
    @media (prefers-reduced-motion:reduce){.b,.c1,.c2,.c3{animation:none}}'''

    def cursor(cls, x, y, col):
        return (f'<g transform="translate({x} {y})"><g class="{cls}"><path d="M0 0L8 27L14 16L26 13Z" fill="{col}" stroke="{p["bg1"]}" stroke-width="2.5" stroke-linejoin="round"/>'
                f'<rect x="20" y="24" width="50" height="19" rx="9.5" fill="{col}"/><rect x="30" y="31" width="30" height="5" rx="2.5" fill="{p["bg1"]}"/></g></g>')
    svg = f'''
    <rect x="186" y="74" width="428" height="214" rx="16" fill="{p["panel"]}" stroke="{p["stroke"]}" stroke-width="2"/>
    <path d="M186 106H614" stroke="{p["stroke"]}" stroke-width="2"/><circle cx="206" cy="90" r="5" fill="{p["faint"]}"/><circle cx="223" cy="90" r="5" fill="{p["faint"]}"/><circle cx="240" cy="90" r="5" fill="{p["faint"]}"/>
    <rect x="300" y="83" width="200" height="14" rx="7" fill="{p["panel2"]}"/>
    <g class="b"><rect x="206" y="124" width="96" height="146" rx="10" fill="{p["panel2"]}"/><rect x="220" y="142" width="56" height="8" rx="4" fill="{c}"/><rect x="220" y="164" width="66" height="7" rx="3.5" fill="{p["faint"]}"/><rect x="220" y="184" width="48" height="7" rx="3.5" fill="{p["faint"]}"/><rect x="220" y="204" width="60" height="7" rx="3.5" fill="{p["faint"]}"/></g>
    <g class="b" style="animation-delay:1.2s"><rect x="318" y="124" width="166" height="92" rx="10" fill="{p["panel2"]}"/>
      <path d="M330 196L356 172L380 182L410 150L438 162L470 138" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>
    <g class="b" style="animation-delay:2.2s"><rect x="318" y="230" width="166" height="40" rx="10" fill="{c}"/><rect x="368" y="246" width="66" height="8" rx="4" fill="#fff"/></g>
    <g class="b" style="animation-delay:3.2s"><rect x="500" y="124" width="96" height="66" rx="10" fill="{p["purple"]}" opacity=".85"/><circle cx="548" cy="157" r="17" fill="none" stroke="#fff" stroke-width="5" stroke-dasharray="76 31"/></g>
    <g class="b" style="animation-delay:3.8s"><rect x="500" y="204" width="96" height="66" rx="10" fill="{p["pink"]}" opacity=".85"/><rect x="516" y="222" width="64" height="8" rx="4" fill="#fff"/><rect x="516" y="242" width="42" height="8" rx="4" fill="#fff" opacity=".7"/></g>
    {cursor("c1", 276, 196, p["gold"])}{cursor("c2", 452, 176, p["green"])}{cursor("c3", 560, 236, p["teal"])}'''
    return css, svg


# slug, name, role line, one-liner, stack line, accent key, drawing
CARDS = [
    ("aipager", "aipager", "CREATOR / OPEN SOURCE", "Control Claude Code from your phone",
     "Python / Telegram / MIT", "blue", art_aipager),
    ("ilayer", "iLayer", "FULLSTACK / 2025 - 2026", "Cross-chain swaps, solver to interface",
     "Python / FastAPI / LayerZero", "blue", art_ilayer),
    ("xoul", "Xoul.ai", "WEB + MOBILE / 2024 - 2026", "AI characters you can chat with and call",
     "React Native / Socket.io / WebRTC", "blue", art_xoul),
    ("kylix", "Kylix Finance", "FRONTEND / 2024 - 2025", "Cross-chain lending on Polkadot",
     "TypeScript / Polkadot.js / R3F", "blue", art_kylix),
    ("4pitch", "4PITCH", "ADVISOR / 2025 - NOW", "Pitch decks become living profiles",
     "Product / Technical direction", "blue", art_4pitch),
    ("spila", "Spila", "CO-FOUNDER / 2020 - NOW", "Frontend teams for web3 products",
     "DEX / Lending / Protocols", "blue", art_spila),
]


def card(p, spec):
    slug, name, role, line, stack, key, art = spec
    c = p[key]
    css, body = art(p, c)
    stars = "".join(f'<circle cx="{(i * 283 + 41) % 800}" cy="{(i * 97 + 29) % 300}" r="{1.2 + i % 2}" fill="{p["star"]}" opacity="{.2 + i % 3 * .12:.2f}"/>'
                    for i in range(22))
    alt = f"{name}. {line}. {stack.replace(' / ', ', ')}."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 470" width="800" height="470" role="img" aria-label="{alt}">
  <title>{alt}</title>
  <style>{css}
    @media (prefers-reduced-motion:reduce){{.mv{{display:none}}}}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{p["bg1"]}"/><stop offset="1" stop-color="{p["bg2"]}"/></linearGradient>
    <radialGradient id="glow"><stop offset="0" stop-color="{c}" stop-opacity="{p["glow"]}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>
    <clipPath id="card"><rect width="800" height="470" rx="22"/></clipPath>
  </defs>
  <g clip-path="url(#card)">
    <rect width="800" height="470" fill="url(#bg)"/>
    <ellipse cx="400" cy="180" rx="400" ry="210" fill="url(#glow)"/>{stars}{body}
    <text x="34" y="42" font-size="19" font-weight="600" letter-spacing="1.5" fill="{c}" font-family="{MONO}">{role}</text>
    <path d="M744 44L766 22M748 22H766V40" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <text x="32" y="362" font-size="46" font-weight="800" letter-spacing="-1" fill="{p["text"]}" font-family="{SANS}">{name}</text>
    <text x="34" y="401" font-size="27" fill="{p["muted"]}" font-family="{SANS}">{line}</text>
    <text x="34" y="440" font-size="22" fill="{c}" font-family="{MONO}">{stack}</text>
  </g>
  <rect x="1" y="1" width="798" height="468" rx="22" fill="none" stroke="{p["stroke"]}" stroke-width="2"/>
</svg>
'''


def main():
    for p in (DARK, LIGHT):
        files = {f"hero-{p['name']}.svg": hero(p)}
        files.update({f"card-{s[0]}-{p['name']}.svg": card(p, s) for s in CARDS})
        for fn, svg in files.items():
            (OUT / fn).write_text(svg)
            print(f"{fn}: {len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
