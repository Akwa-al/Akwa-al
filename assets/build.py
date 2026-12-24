import math
from pathlib import Path

OUT = Path(__file__).parent
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
THEMES = {
    "dark": dict(fg="#F0F6FC", soft="#9198A1", dead="#4A525C", block="#262C36", hot="#FF6B3D"),
    "light": dict(fg="#1F2328", soft="#59636E", dead="#B4BDC7", block="#E4E8ED", hot="#E5481A"),
}

# bottom row first, (label, width)
ROWS = [
    [("Python", 218), ("TypeScript", 262), ("C++", 190), ("Lua", 206)],
    [("Linux", 178), ("Git", 146), ("React", 184), ("Next.js", 204)],
    [("Local models", 270), ("LLMs", 176)],
]
STEPS = [(4, "start", "idea"), (232, "middle", "prototype"), (430, "middle", "it breaks"),
         (662, "middle", "rebuild"), (896, "end", "ship")]

S = 44  # the square
H = S / 2


class Track:
    """Records where the square is over time, then bakes it into CSS keyframes."""

    def __init__(self, t, x, y, r=0):
        self.t, self.x, self.y, self.r = t, x, y, r
        self.keys = []
        self.mark()

    def mark(self, sx=1, sy=1):
        # squash from the feet, not the middle
        self.keys.append((self.t, self.x, self.y + H * (1 - sy), self.r, sx, sy))

    def wait(self, d):
        self.mark()
        self.t += d
        self.mark()
        return self

    def run(self, d, f):
        """f(p) -> x, y, r, sx, sy for p in 0..1"""
        n = max(2, round(d * 36))
        t0 = self.t
        for i in range(1, n + 1):
            p = i / n
            self.t = t0 + d * p
            self.x, self.y, self.r, sx, sy = f(p)
            self.mark(sx, sy)
        return self

    def crouch(self, d=.16, k=.2):
        x, y, r = self.x, self.y, self.r
        return self.run(d, lambda p: (x, y, r, 1 + k * .7 * math.sin(p * math.pi / 2),
                                      1 - k * math.sin(p * math.pi / 2)))

    def land(self, d=.24, k=.2):
        x, y, r = self.x, self.y, self.r
        def f(p):
            q = k * math.exp(-3 * p) * math.cos(p * 7) * (1 - p)
            return x, y, r, 1 + q * .7, 1 - q
        return self.run(d, f)

    def hop(self, x1, y1, lift, d, spin=90):
        """Ballistic arc: constant gravity, peaking `lift` above the higher end."""
        x0, y0, r0 = self.x, self.y, self.r
        top = min(y0, y1) - lift
        a, b = math.sqrt(y0 - top), math.sqrt(y1 - top)
        peak = a / (a + b)
        g = (y0 - top) / peak ** 2
        return self.run(d, lambda p: (x0 + (x1 - x0) * p, top + g * (p - peak) ** 2,
                                      r0 + spin * p, 1, 1))

    def fall(self, x1, y1, r1, d):
        x0, y0, r0 = self.x, self.y, self.r
        return self.run(d, lambda p: (x0 + (x1 - x0) * p, y0 + (y1 - y0) * p * p,
                                      r0 + (r1 - r0) * p * p, 1, 1))

    def rattle(self, d=.5, amp=9):
        x, y, r = self.x, self.y, self.r
        return self.run(d, lambda p: (x, y, r + amp * math.sin(p * 20) * (1 - p) ** 2, 1, 1))

    def css(self, name, total):
        rows, prev = [], None
        for t, x, y, r, sx, sy in self.keys:
            v = f"translate({x:.1f}px,{y:.1f}px)scale({sx:.3f},{sy:.3f})rotate({r:.1f}deg)"
            pct = f"{100 * t / total:.2f}%"
            if (pct, v) != prev:
                rows.append(f"{pct}{{transform:{v}}}")
                prev = (pct, v)
        x, y, r = self.x, self.y, self.r
        end = f"translate({x:.1f}px,{y:.1f}px)scale(1,1)rotate({r:.1f}deg)"
        return end, f"@keyframes {name}{{{''.join(rows)}100%{{transform:{end}}}}}"


def steps(name, prop, total, pairs):
    return f"@keyframes {name}{{" + "".join(
        f"{100 * t / total:.2f}%{{{prop}:{v}}}" for t, v in pairs) + "}"


def svg(box, label, css, body):
    x, y, w, h = box
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{label}"><title>{label}</title><style>{css}'
            "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
            f"</style>{body}</svg>\n")


SQUARE = f'<rect x="{-H}" y="{-H}" width="{S}" height="{S}" rx="3"/>'

# --- hero -------------------------------------------------------------------
WORD = ("M40 340 126 80H204L290 340H224L210.1 298H119.9L106 340Z M135.1 252H194.9L165 162Z "  # A
        "M330 80H392V222L474 160H556L474 222 566 340H488L424.9 259.1 392 284V340H330Z "     # k
        "M578 160H640L672 259 712 160H764L804 259 836 160H898L840 340H778L738 236 698 340H636Z "  # w
        "M1020 158A92 92 0 1 0 1020 342A92 92 0 0 0 1062 331.8V340H1122V160H1062V168.2A92 92 0 0 0 1020 158Z "
        "M1020 210A40 40 0 1 1 1020 290A40 40 0 1 1 1020 210Z")                              # a


def wedge(ax, ay, bx, by, wall):
    """Rest a square flat against the wall a->b until its far corner hits wall(y)."""
    n = math.hypot(bx - ax, by - ay)
    dx, dy = (bx - ax) / n, (by - ay) / n
    lo, hi = 0, n
    for _ in range(50):
        m = (lo + hi) / 2
        qx, qy = ax + dx * m, ay + dy * m
        if qx + S * dy < wall(qy - S * dx):
            lo = m
        else:
            hi = m
    return qx - H * dx + H * dy, qy - H * dy - H * dx, -math.degrees(math.asin(dx))


def hero(c):
    jam1 = wedge(204, 80, 290, 340, lambda y: 330)
    jam2 = wedge(640, 160, 672, 259, lambda y: 712 - (y - 160) * 40 / 99)
    A, K, ARM = (165, 58), (361, 58), (515, 138)
    W1, W2, W3, STEM, DOT = (609, 138), (738, 138), (867, 138), (1092, 138), (1168, 318)
    fade = .7

    def enter(t):
        return Track(t, A[0], -90).fall(*A, 0, .38).land()

    one = enter(fade + .3)
    t1 = one.keys[0][0]
    one.wait(.45).crouch(.3, .28).hop(308, 132, 30, .46, 60)
    one.fall(jam1[0], jam1[1], 90 + jam1[2], .3).rattle()
    dead1 = one.t

    two = enter(dead1 + .35)
    t2 = two.keys[0][0]
    two.wait(.3).crouch(.22).hop(*K, 44, .5).land().wait(.1).crouch().hop(*ARM, 34, .46).land()
    two.wait(.08).crouch().hop(*W1, 40, .4).land().wait(.12).crouch(.16, .14)
    two.hop(jam2[0], jam2[1] - 26, 30, .36, 60)
    two.fall(jam2[0], jam2[1], 360 + jam2[2], .1).rattle()
    dead2 = two.t

    three = enter(dead2 + .35)
    t3 = three.keys[0][0]
    three.wait(.2).crouch().hop(*K, 44, .46).land(.14).crouch(.1).hop(*ARM, 34, .42).land(.14)
    three.crouch(.1).hop(*W1, 40, .36).land(.14).crouch(.1).hop(*W2, 52, .4).land(.14)
    three.crouch(.1).hop(*W3, 46, .4).land(.16).wait(.25).crouch(.34, .34)
    three.hop(*STEM, 78, .62, 180).land(.3).wait(.15).crouch(.12, .14).hop(*DOT, 34, .5).land(.5, .3)
    done = three.t
    total = done + 9

    css = [f"text{{font:600 38px {FONT};fill:{c['soft']};text-anchor:end}}"]
    body = [f'<path fill="{c["fg"]}" fill-rule="evenodd" d="{WORD}"/>']
    for i, (tr, born, died) in enumerate([(one, t1, dead1), (two, t2, dead2), (three, t3, None)], 1):
        # the finished picture fades out where it stands, then each attempt starts over
        end, _ = tr.css("x", total)
        hold = [(0, tr.x, tr.y, tr.r, 1, 1), (fade, tr.x, tr.y, tr.r, 1, 1)]
        k0 = tr.keys[0]
        tr.keys = hold + [(fade + .02,) + k0[1:]] + tr.keys
        end, frames = tr.css(f"m{i}", total)
        fill = c["dead"] if died else c["hot"]
        css += [frames,
                steps(f"o{i}", "opacity", total, [(0, 1), (fade - .1, 0), (born - .01, 0), (born, 1), (total, 1)]),
                f".s{i}{{transform:{end};fill:{fill};animation:m{i} {total:.2f}s linear infinite,"
                f"o{i} {total:.2f}s linear infinite" +
                (f",f{i} {total:.2f}s linear infinite" if died else "") + "}"]
        if died:
            css.append(steps(f"f{i}", "fill", total, [(0, fill), (fade, fill), (fade + .02, c["hot"]),
                                                       (died - .2, c["hot"]), (died + .25, fill), (total, fill)]))
        body.append(f'<g class="s{i}">{SQUARE}</g>')

    spans = [("attempt 1", t1, t2), ("attempt 2", t2, t3), ("attempt 3", t3, done - .45), ("it works.", done - .45, None)]
    for i, (word, a, b) in enumerate(spans, 1):
        if b:
            pairs = [(0, 0), (a, 0), (a + .01, 1), (b, 1), (b + .01, 0), (total, 0)]
        else:
            pairs = [(0, 1), (fade - .1, 0), (a, 0), (a + .01, 1), (total, 1)]
        css += [steps(f"t{i}", "opacity", total, pairs),
                f".t{i}{{opacity:{0 if b else 1};animation:t{i} {total:.2f}s linear infinite}}"]
        body.append(f'<text class="t{i}" x="1190" y="6">{word}</text>')
    return svg((38, -46, 1154, 400), "Akwa", "".join(css), "".join(body))


# --- how I build ------------------------------------------------------------
def method(c):
    y = 60
    s = 26 / S
    total = 11
    path = [(14, y), (386, y)]
    dip = [(p, 386 + 104 * p, y + 118 * math.sin(math.pi * p) ** .9) for p in [i / 30 for i in range(31)]]
    pts = [(0, *path[0]), (.8, *path[0]), (3.1, *path[1]), (3.5, *path[1])]
    pts += [(3.5 + 2.1 * p, x, yy) for p, x, yy in dip[1:]]
    pts += [(5.8, 490, y), (8, 883, y), (total, 883, y)]
    frames = "@keyframes go{" + "".join(
        f"{100 * t / total:.2f}%{{transform:translate({x:.1f}px,{yy:.1f}px)scale({s:.3f})}}" for t, x, yy in pts) + "}"
    d = "M" + " ".join(f"{x:.1f} {yy:.1f}" for _, x, yy in dip)
    css = (f"text{{font:600 30px {FONT};fill:{c['fg']}}}.why{{fill:{c['soft']};font-weight:400}}" + frames +
           f".go{{fill:{c['hot']};transform:translate(883px,{y}px)scale({s:.3f});animation:go {total}s linear infinite}}")
    body = [
        f'<path d="M4 {y}H352L386 {y + 12}" fill="none" stroke="{c["fg"]}" stroke-width="7"/>',
        f'<path d="M404 {y + 2}l13 9M432 {y + 16}l15-7M462 {y - 4}l9 11" fill="none" stroke="{c["fg"]}" stroke-width="7"/>',
        f'<path d="{d}" fill="none" stroke="{c["soft"]}" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/>',
        f'<path d="M490 {y}H896" stroke="{c["fg"]}" stroke-width="26"/>',
        f'<g class="go">{SQUARE}</g>',
    ]
    body += [f'<text x="{x}" y="24" text-anchor="{a}">{w}</text>' for x, a, w in STEPS]
    body.append('<text class="why" x="438" y="222" text-anchor="middle">find out exactly why</text>')
    return svg((0, -6, 900, 258), "How I build: idea, prototype, it breaks, find out exactly why, rebuild, ship",
               css, "".join(body))


# --- stack ------------------------------------------------------------------
def stack(c):
    bh, gap, base = 64, 6, 300
    shift = [0, 74, 196]
    css = [f"text{{font:600 30px {FONT};fill:{c['fg']};text-anchor:middle}}rect{{fill:{c['block']}}}.hot rect{{fill:{c['hot']}}}"
           "@keyframes drop{0%{transform:translateY(-420px);animation-timing-function:cubic-bezier(.5,0,.9,.6)}"
           "62%{transform:none;animation-timing-function:ease-out}78%{transform:translateY(-9px);animation-timing-function:ease-in}"
           "100%{transform:none}}.b{animation:drop .7s backwards}"]
    body, n = [], 0
    for r, row in enumerate(ROWS):
        x, y = shift[r], base - (r + 1) * bh - r * gap
        for word, w in row:
            body.append(f'<g class="b" style="animation-delay:{.3 + n * .16:.2f}s"><rect x="{x}" y="{y}" width="{w}" '
                        f'height="{bh}" rx="4"/><text x="{x + w / 2}" y="{y + 43}">{word}</text></g>')
            x += w + 8
            n += 1
    top = base - 3 * bh - 2 * gap
    body.append(f'<g class="b hot" style="animation-delay:{.6 + n * .16:.2f}s">'
                f'<rect x="560" y="{top - S - gap}" width="{S}" height="{S}" rx="3"/></g>')
    names = ", ".join(w for row in ROWS for w, _ in row)
    return svg((0, 40, 900, 262), f"What I build with: {names}", "".join(css), "".join(body))


if __name__ == "__main__":
    for theme, colours in THEMES.items():
        for name, draw in (("hero", hero), ("method", method), ("stack", stack)):
            f = OUT / f"{name}-{theme}.svg"
            f.write_text(draw(colours), encoding="utf-8", newline="\n")
            print(f.name, f"{f.stat().st_size / 1024:.0f} KB")
