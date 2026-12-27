"""Gera a abertura do perfil: o nome e um shooter espacial sobre o gráfico de contribuições.

Uso: python scripts/shooter.py <usuario> <pasta-de-saida>   (requer gh autenticado)
"""
import json
import pathlib
import subprocess
import sys

QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
weeks{contributionDays{weekday contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEME = dict(bg="#05080b", dots=["#121c23", "#12414c", "#1b7f93", "#35b9d3", "#5de8ff"], ship="#f2fbfd", accent="#5de8ff")
TITLE = pathlib.Path(__file__).parent.parent / "assets" / "titulo.svg.txt"
PITCH, CELL, PAD, TOP = 16, 12, 30, 168
SPEED = 260     # px/s da nave
BOLT = 420      # px/s do raio
RELOAD = 0.16   # s entre tiros


def fetch(user):
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"u={user}"],
                         check=True, capture_output=True, encoding="utf-8").stdout
    weeks = json.loads(out)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(x, d["weekday"], LEVELS.index(d["contributionLevel"])) for x, w in enumerate(weeks) for d in w["contributionDays"]]


def simulate(cells, ship_y):
    """Ida: metade de baixo de cada coluna. Volta: o que sobrou."""
    cols = {}
    for x, y, lv in cells:
        if lv:
            cols.setdefault(x, []).append(y)
    first, second = [], []
    for x in sorted(cols):
        ys = sorted(cols[x], reverse=True)
        k = (len(ys) + 1) // 2
        first.append((x, ys[:k]))
        if ys[k:]:
            second.append((x, ys[k:]))
    t, pos = 0.6, center(0)
    path, shots = [(0, pos), (t, pos)], []
    for x, ys in first + second[::-1]:
        cx = center(x)
        t += abs(cx - pos) / SPEED
        pos = cx
        path.append((t, pos))
        for y in ys:
            shots.append((x, y, t, t + (ship_y - top(y) - CELL) / BOLT))
            t += RELOAD
        path.append((t, pos))
    t += abs(pos - center(0)) / SPEED + 0.3
    path.append((t, center(0)))
    return path, shots, max([t] + [s[3] for s in shots]) + 1.6


def center(x):
    return PAD + x * PITCH + CELL / 2


def top(y):
    return TOP + y * PITCH


def render(cells, theme):
    cols = max(x for x, _, _ in cells) + 1
    width = PAD * 2 + cols * PITCH - (PITCH - CELL)
    ship_y = top(7) + 34
    height = ship_y + 44
    path, shots, total = simulate(cells, ship_y)
    pct = lambda t: f"{t / total * 100:.3f}%"
    css, body = [], []
    hit = {(x, y): i for i, (x, y, _, _) in enumerate(shots)}
    for x, y, lv in cells:
        pos = f'x="{PAD + x * PITCH}" y="{top(y)}" width="{CELL}" height="{CELL}" rx="2.5"'
        body.append(f'<rect {pos} fill="{theme["dots"][0]}"/>')
        if lv:
            body.append(f'<rect class="a c{hit[x, y]}" {pos} fill="{theme["dots"][lv]}"/>')
    for i, (x, y, t0, t1) in enumerate(shots):
        cx, cy = center(x), top(y) + CELL / 2
        fall = top(y) + CELL - ship_y
        css.append(
            f"@keyframes c{i}{{0%,{pct(t1)}{{opacity:1}}{pct(t1 + .05)},{pct(total - .7)}{{opacity:0}}{pct(total - .2)},100%{{opacity:1}}}}.c{i}{{animation-name:c{i}}}"
            f"@keyframes b{i}{{0%,{pct(t0)}{{opacity:0;transform:none}}{pct(t0 + .01)}{{opacity:1;transform:none}}{pct(t1)}{{opacity:1;transform:translateY({fall:.0f}px)}}{pct(t1 + .01)},100%{{opacity:0;transform:translateY({fall:.0f}px)}}}}.b{i}{{animation-name:b{i}}}"
            f"@keyframes e{i}{{0%,{pct(t1)}{{opacity:0;transform:scale(.3)}}{pct(t1 + .02)}{{opacity:1;transform:scale(.5)}}{pct(t1 + .35)},100%{{opacity:0;transform:scale(1.7)}}}}.e{i}{{animation-name:e{i};transform-origin:{cx:.0f}px {cy:.0f}px}}")
        body.append(f'<path class="a o b{i}" d="M{cx + 2:.1f} {ship_y - 18}l-6 10h4l-2.500 8 7-11h-4l3.500-7z" fill="{theme["accent"]}"/>')
        body.append(f'<path class="a o e{i}" d="M{cx:.0f} {cy - 9:.0f}v5M{cx:.0f} {cy + 4:.0f}v5M{cx - 9:.0f} {cy:.0f}h5M{cx + 4:.0f} {cy:.0f}h5M{cx - 6:.0f} {cy - 6:.0f}l3 3M{cx + 3:.0f} {cy + 3:.0f}l3 3M{cx + 6:.0f} {cy - 6:.0f}l-3 3M{cx - 3:.0f} {cy + 3:.0f}l-3 3" stroke="{theme["accent"]}" stroke-width="1.6" fill="none"/>')
    steps = "".join(f"{pct(t)}{{transform:translateX({p:.1f}px)}}" for t, p in path) + f"100%{{transform:translateX({path[-1][1]:.1f}px)}}"
    css.append(f"@keyframes ship{{{steps}}}.ship{{animation-name:ship;transform:translateX({center(0)}px)}}")
    ship = (f'<g class="a ship"><path class="f" d="M-3 {ship_y + 15}h6l-3 9z" fill="{theme["accent"]}"/>'
            f'<path d="M0 {ship_y - 6}L4 {ship_y + 5}L13 {ship_y + 15}H-13L-4 {ship_y + 5}Z" fill="{theme["ship"]}"/>'
            f'<path d="M0 {ship_y + 1}l3 9h-6z" fill="{theme["accent"]}"/></g>')
    base = (f".a{{animation-duration:{total:.2f}s;animation-timing-function:linear;animation-iteration-count:infinite}}.o{{opacity:0}}"
            ".f{animation:f .18s steps(2) infinite}@keyframes f{50%{opacity:.35}}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    w = width
    back = (f'<rect width="{w}" height="{height}" fill="{theme["bg"]}"/>'
            f'<path d="M{w - 130} 0H{w}V74L{w - 48} 146H{w - 92}L{w - 62} 88H{w - 176}Z" fill="{theme["accent"]}"/>'
            f'<path d="M{w - 150} 0L{w - 206} 102H{w - 92}" fill="none" stroke="{theme["accent"]}" stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="Lucas KIHO"><style>{base}{"".join(css)}</style>{back}{TITLE.read_text(encoding="utf-8")}{"".join(body)}{ship}</svg>\n')


if __name__ == "__main__":
    user, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    (out / "abertura.svg").write_text(render(fetch(user), THEME), encoding="utf-8")
