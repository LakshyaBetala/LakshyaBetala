"""Draws the last 12 months of GitHub contributions as a city: one tower per day."""
import json, os, urllib.request
from datetime import date

USER = "LakshyaBetala"


def fetch():
    now = date.today().year
    days = "contributionCalendar{totalContributions weeks{contributionDays{weekday contributionCount}}}"
    years = " ".join(
        f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
        "{contributionCalendar{totalContributions}}" for y in (now - 2, now - 1, now))
    query = f'{{user(login:"{USER}"){{last:contributionsCollection{{{days}}} {years}}}}}'
    req = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"})
    user = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]
    cal = user["last"]["contributionCalendar"]
    weeks = [[(d["weekday"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks, [
        (y, user[f"y{y}"]["contributionCalendar"]["totalContributions"]) for y in (now - 2, now - 1, now)]


def mix(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}" for i in (1, 3, 5))


def colour(t):  # the banner's colours: indigo, violet, cyan
    return mix("#4338ca", "#8b5cf6", t * 2) if t < .5 else mix("#8b5cf6", "#22d3ee", t * 2 - 1)


def poly(points, fill, extra=""):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}Z" fill="{fill}"{extra}/>'


def city(weeks, ox, oy, wx, wy, dx, dy, tall):
    top = max([n for w in weeks for _, n in w] + [1])
    out, g = [], .84  # g: tower footprint, the rest is street
    for i, week in enumerate(weeks):
        for d, n in week:
            x, y = ox + i * wx + d * dx, oy + i * wy + d * dy
            a, b, c, e = (x, y), (x + wx*g, y + wy*g), (x + wx*g + dx*g, y + wy*g + dy*g), (x + dx*g, y + dy*g)
            if not n:
                out.append(poly((a, b, c, e), "#1b2340"))
                continue
            t = (n / top) ** .5
            h, col = 5 + t * tall, colour(min(1, t * 1.35))
            up = lambda p: (p[0], p[1] - h)
            out.append(
                f'<g class="t" style="transform-origin:0 {c[1]:.1f}px;animation-delay:{.2 + i * .03:.2f}s">'
                + poly((e, c, up(c), up(e)), mix(col, "#0b1020", .45)) + poly((b, c, up(c), up(b)), mix(col, "#0b1020", .68))
                + poly((up(a), up(b), up(c), up(e)), col)
                + poly((up(a), up(b), up(c), up(e)), "#fff", f' class="s" style="animation-delay:{3 + i * .06:.2f}s"') + "</g>")
    return "".join(out)


def draw(total, weeks, years):
    W, H = 1000, 650  # text is large because phones show this at about a third of its size
    active, count = sum(n > 0 for w in weeks for _, n in w), sum(len(w) for w in weeks)
    before, now, most = years[1][1], years[2][1], max(1, max(n for _, n in years))
    text = lambda x, y, size, s, fill="#fff", weight=400: (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}">{s}</text>')
    body = [text(34, 136, 132, f"{total:,}", "url(#n)", 800), text(40, 186, 33, "contributions in the last 12 months", "#c7d2fe")]
    for k, (y, n) in enumerate(years):
        yy, w = 78 + k * 52, max(6, 160 * n / most)
        body.append(text(608, yy, 32, y, "#a5b4fc")
                    + f'<rect class="b" x="698" y="{yy - 24}" width="{w:.0f}" height="26" rx="5" fill="{colour(k / 2)}" '
                    f'style="transform-origin:698px 0;animation-delay:{.3 + k * .25:.2f}s"/>'
                    + text(712 + round(w), yy, 32, f"{n:,}", weight=700))
    body.append(city(weeks, 122, 330, 15.2, 3, -11.5, 8.5, 180))
    body.append(text(40, 560, 36, f"{active} active days out of {count}", weight=700))
    if before and now >= 2 * before:
        body.append(text(40, 608, 36, f"{now // before}× as many as {years[1][0]}", "#22d3ee", 700))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="'Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif" role="img">
<title>{total:,} contributions in the last 12 months, {active} active days</title>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0b1020"/><stop offset=".55" stop-color="#17143a"/><stop offset="1" stop-color="#062a3a"/></linearGradient>
<linearGradient id="n"><stop stop-color="#fff"/><stop offset="1" stop-color="#67e8f9"/></linearGradient></defs>
<style>.t{{animation:up .9s cubic-bezier(.2,1.3,.4,1) both}}.b{{animation:out .9s cubic-bezier(.2,.8,.2,1) both}}.s{{opacity:0;animation:shine 7s linear infinite}}
@keyframes up{{from{{transform:scaleY(0)}}}}@keyframes out{{from{{transform:scaleX(0)}}}}@keyframes shine{{4%{{opacity:.75}}12%,to{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.t,.b,.s{{animation:none}}}}</style>
<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>{"".join(body)}</svg>'''


if __name__ == "__main__":
    total, weeks, years = fetch()
    assert total > 0 and total == sum(n for w in weeks for _, n in w), "contribution data looks wrong, keeping the old picture"
    with open("contributions.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(draw(total, weeks, years))
