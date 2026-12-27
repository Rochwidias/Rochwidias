#!/usr/bin/env python3
"""Generate stats SVG cards for the profile README.

Outputs dist/stats.svg and dist/top-langs.svg.
Uses GITHUB_TOKEN if available (for commit counts via GraphQL).
"""
import html
import json
import os
import urllib.request

USER = "Rochwidias"
BG = "#0B1220"
FG = "#E2E8F0"
MUTED = "#94A3B8"
ACCENT = "#38BDF8"
BORDER = "#1E293B"

LANG_COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5",
    "HTML": "#e34c26", "CSS": "#563d7c", "Dart": "#00B4AB",
    "Go": "#00ADD8", "Rust": "#dea584", "Java": "#b07219",
    "Shell": "#89e051", "C++": "#f34b7d", "C": "#555555",
    "PHP": "#4F5D95", "Ruby": "#701516", "Swift": "#F05138",
    "Kotlin": "#A97BFF", "Vue": "#41b883", "SCSS": "#c6538c",
}


def fetch(url, token=None):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-stats-gen"})
    if token:
        req.add_header("Authorization", "bearer " + token)
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def text(x, y, s, size, fill, weight=600, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-family="Segoe UI, Ubuntu, Sans-Serif" '
        f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}">{html.escape(str(s))}</text>'
    )


def icon(kind, cx, cy):
    """Draw a small icon with plain SVG shapes (no font glyphs)."""
    if kind == "star":
        pts = "0,-7 1.76,-2.43 6.66,-2.16 2.85,0.93 4.11,5.66 0,3 -4.11,5.66 -2.85,0.93 -6.66,-2.16 -1.76,-2.43"
        return f'<polygon points="{pts}" transform="translate({cx},{cy}) scale(0.85)" fill="{ACCENT}"/>'
    if kind == "commit":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="5" fill="none" stroke="{ACCENT}" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="2" fill="{ACCENT}"/>'
        )
    if kind == "repo":
        return (
            f'<rect x="{cx - 6}" y="{cy - 6}" width="12" height="12" rx="2.5" fill="none" stroke="{ACCENT}" stroke-width="2"/>'
            f'<line x1="{cx - 6}" y1="{cy}" x2="{cx + 6}" y2="{cy}" stroke="{ACCENT}" stroke-width="2"/>'
        )
    if kind == "people":
        return (
            f'<circle cx="{cx}" cy="{cy - 2.5}" r="2.6" fill="{ACCENT}"/>'
            f'<path d="M {cx - 5.5},{cy + 6} a 5.5,5.5 0 0 1 11,0" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round"/>'
        )
    return ""


def stats_card(stars, commits, repos, followers):
    W, H = 500, 200
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" rx="12" fill="{BG}" stroke="{BORDER}"/>',
        text(20, 34, f"{USER} — GitHub Stats", 16, ACCENT),
    ]
    tiles = [
        ("Total Stars", stars, "star"),
        ("Commits (1y)", commits, "commit"),
        ("Public Repos", repos, "repo"),
        ("Followers", followers, "people"),
    ]
    xs = [20, 260]
    ys = [56, 128]
    for i, (label, value, ic) in enumerate(tiles):
        x, y = xs[i % 2], ys[i // 2]
        p.append(f'<rect x="{x}" y="{y}" width="220" height="60" rx="8" fill="#111a2e"/>')
        p.append(icon(ic, x + 22, y + 22))
        p.append(text(x + 38, y + 26, label, 11, MUTED))
        p.append(text(x + 14, y + 50, value, 22, FG, 700))
    p.append("</svg>")
    return "\n".join(p)


def langs_card(langs):
    W, H = 500, 210
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" rx="12" fill="{BG}" stroke="{BORDER}"/>',
        text(20, 34, "Most Used Languages", 16, ACCENT),
    ]
    total = sum(v for _, v in langs) or 1
    y = 52
    for name, val in langs:
        pct = round(val * 100.0 / total, 1)
        color = LANG_COLORS.get(name, "#64748b")
        p.append(text(20, y + 12, name, 12, FG))
        p.append(text(480, y + 12, f"{pct}%", 12, MUTED, anchor="end"))
        p.append(f'<rect x="20" y="{y + 16}" width="460" height="6" rx="3" fill="#1e293b"/>')
        p.append(f'<rect x="20" y="{y + 16}" width="{round(460 * val / total)}" height="6" rx="3" fill="{color}"/>')
        y += 24
    p.append("</svg>")
    return "\n".join(p)


def main():
    token = os.environ.get("GITHUB_TOKEN")
    user = fetch(f"https://api.github.com/users/{USER}", token)
    repos = [
        r for r in fetch(f"https://api.github.com/users/{USER}/repos?per_page=100", token)
        if not r["fork"]
    ]
    stars = sum(r["stargazers_count"] for r in repos)

    lang_totals = {}
    for r in repos:
        try:
            for lang, b in fetch(r["languages_url"], token).items():
                lang_totals[lang] = lang_totals.get(lang, 0) + b
        except Exception:
            pass
    top = sorted(lang_totals.items(), key=lambda kv: -kv[1])[:6]

    commits = "—"
    if token:
        try:
            q = 'query{user(login:"%s"){contributionsCollection{totalCommitContributions}}}' % USER
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=json.dumps({"query": q}).encode(),
                headers={"Authorization": "bearer " + token, "User-Agent": "profile-stats-gen"},
            )
            data = json.load(urllib.request.urlopen(req))
            commits = data["data"]["user"]["contributionsCollection"]["totalCommitContributions"]
        except Exception:
            pass

    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w") as f:
        f.write(stats_card(stars, commits, user["public_repos"], user["followers"]))
    with open("dist/top-langs.svg", "w") as f:
        f.write(langs_card(top))
    print("wrote dist/stats.svg and dist/top-langs.svg")


if __name__ == "__main__":
    main()
