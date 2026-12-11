"""Gera profile/stats.svg e profile/top-langs.svg usando só a API do GitHub.

Roda no GitHub Actions (usa GITHUB_TOKEN, se houver) e não depende de
serviços externos como o github-readme-stats.
"""
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER") or (sys.argv[1] if len(sys.argv) > 1 else "Magnolima90")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "profile")

BG, BORDER, TITLE, TEXT, MUTED = "#0d1117", "#30363d", "#58a6ff", "#c9d1d9", "#8b949e"
FONT = "font-family:'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif"


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-stats")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def repos():
    page, todos = 1, []
    while True:
        lote = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        todos += lote
        if len(lote) < 100:
            return [r for r in todos if not r["fork"]]
        page += 1


def total_commits():
    try:
        return api(f"/search/commits?q=author:{USER}&per_page=1")["total_count"]
    except Exception:
        return None


def card(height, corpo):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="{height}" '
        f'viewBox="0 0 400 {height}">'
        f'<rect x="0.5" y="0.5" width="399" height="{height - 1}" rx="8" '
        f'fill="{BG}" stroke="{BORDER}"/>{corpo}</svg>\n'
    )


def stats_svg(user, rs, commits):
    linhas = [
        ("⭐", "Estrelas recebidas", sum(r["stargazers_count"] for r in rs)),
        ("📦", "Repositórios públicos", len(rs)),
        ("🔨", "Commits", commits if commits is not None else "—"),
        ("👥", "Seguidores", user["followers"]),
    ]
    corpo = (f'<text x="25" y="35" style="{FONT};font-size:17px;font-weight:600" '
             f'fill="{TITLE}">Estatísticas do GitHub</text>')
    for i, (ic, rot, val) in enumerate(linhas):
        y = 72 + i * 28
        corpo += (f'<text x="25" y="{y}" style="{FONT};font-size:14px" fill="{TEXT}">'
                  f'{ic}  {rot}:</text>'
                  f'<text x="375" y="{y}" text-anchor="end" style="{FONT};font-size:14px;'
                  f'font-weight:700" fill="{TEXT}">{val}</text>')
    return card(185, corpo)


CORES = {
    "HTML": "#e34c26", "CSS": "#663399", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "Python": "#3572A5", "Shell": "#89e051", "PowerShell": "#012456", "SCSS": "#c6538c",
    "Java": "#b07219", "PHP": "#4F5D95", "Vue": "#41b883", "Jupyter Notebook": "#DA5B0B",
}


def langs_svg(rs):
    soma = {}
    for r in rs:
        try:
            for lang, b in api(f"/repos/{USER}/{r['name']}/languages").items():
                soma[lang] = soma.get(lang, 0) + b
        except Exception:
            pass
    total = sum(soma.values()) or 1
    top = sorted(soma.items(), key=lambda x: -x[1])[:6]
    corpo = (f'<text x="25" y="35" style="{FONT};font-size:17px;font-weight:600" '
             f'fill="{TITLE}">Linguagens mais usadas</text>')
    # barra empilhada
    x, largura = 25.0, 350
    corpo += f'<clipPath id="c"><rect x="25" y="52" width="{largura}" height="8" rx="4"/></clipPath><g clip-path="url(#c)">'
    for lang, b in top:
        w = largura * b / total
        corpo += f'<rect x="{x:.1f}" y="52" width="{w + 0.5:.1f}" height="8" fill="{CORES.get(lang, MUTED)}"/>'
        x += w
    corpo += "</g>"
    for i, (lang, b) in enumerate(top):
        col, lin = i % 2, i // 2
        cx, cy = 30 + col * 180, 88 + lin * 28
        corpo += (f'<circle cx="{cx}" cy="{cy - 5}" r="5" fill="{CORES.get(lang, MUTED)}"/>'
                  f'<text x="{cx + 12}" y="{cy}" style="{FONT};font-size:13px" fill="{TEXT}">'
                  f'{escape(lang)} <tspan fill="{MUTED}">{100 * b / total:.1f}%</tspan></text>')
    if not top:
        corpo += f'<text x="25" y="95" style="{FONT};font-size:13px" fill="{MUTED}">Sem dados ainda</text>'
    return card(185, corpo)


def main():
    os.makedirs(OUT, exist_ok=True)
    user, rs = api(f"/users/{USER}"), repos()
    with open(os.path.join(OUT, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(stats_svg(user, rs, total_commits()))
    with open(os.path.join(OUT, "top-langs.svg"), "w", encoding="utf-8") as f:
        f.write(langs_svg(rs))
    print(f"OK: {len(rs)} repositórios processados para {USER}")


if __name__ == "__main__":
    main()
