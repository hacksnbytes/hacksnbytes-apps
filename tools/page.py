"""Build one privacy, support or terms page of this site from an app's Markdown file.

Usage:   python3 tools/page.py <app> <page> <Markdown file>
Example: python3 tools/page.py barodip support ../PressureAlerts/AppStore/Support.md

Then commit and push: GitHub Pages publishes the site from main.
"""
import html, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

SITE = "https://apps.hacksnbytes.com"
APPS = {
    "block-puzzle": ("Block Puzzle Professional", ["privacy", "support"]),
    "anytime-tasks": ("Anytime Tasks", ["privacy", "support"]),
    "barodip": ("Barodip: Pressure Alerts", ["privacy", "support", "terms"]),
    "hr-tracker": ("HR Tracker: Run Walk Coach", ["privacy", "support", "terms"]),
}
PAGE = {"privacy": "Privacy policy", "support": "Support", "terms": "Terms of use"}
DESCRIPTION = {
    "privacy": "What {app} does with your data.",
    "support": "Help and contact for {app}.",
    "terms": "The terms for using {app}.",
}
EMAIL = re.compile(r"(?<![\w.+-])([\w.+-]+@[\w-]+(?:\.[\w-]+)+)")


def inline(text: str, app: str) -> str:
    """Bold, italics, links, bare web addresses and email addresses."""
    kept: list[str] = []

    def keep(fragment: str) -> str:
        kept.append(fragment)
        return f"\x00{len(kept) - 1}\x00"

    def link(m: re.Match) -> str:
        if not m[2].startswith("https://") and m[2] not in [f"../{kind}/" for kind in APPS[app][1]]:
            raise SystemExit(f"{app}: this link does not lead to a page of the site: {m[0]}")
        return keep(f'<a href="{m[2]}">{m[1]}</a>')

    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"https://[^\s<>]*[^\s<>.,;:)]", lambda m: keep(f'<a href="{m[0]}">{m[0]}</a>'), text)
    subject = APPS[app][0].replace(" ", "%20").replace(":", "%3A")
    text = EMAIL.sub(lambda m: keep(f'<a href="mailto:{m[1]}?subject={subject}">{m[1]}</a>'), text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w])_(.+?)_(?![\w])", r"<em>\1</em>", text)
    return re.sub("\x00(\\d+)\x00", lambda m: kept[int(m[1])], text)


def bullets(lines: list[str], app: str) -> str:
    """A list, with one level of nested items indented by two spaces."""
    items: list[tuple[str, list[str]]] = []
    for line in lines:
        if line.startswith("- "):
            items.append((line[2:], []))
        elif line.startswith("  - "):
            items[-1][1].append(line[4:])
        else:
            raise SystemExit(f"{app}: this line does not belong in a list: {line!r}")
    out = []
    for text, nested in items:
        inner = "".join(f"<li>{inline(t, app)}</li>" for t in nested)
        out.append(f"<li>{inline(text, app)}{f'<ul>{inner}</ul>' if inner else ''}</li>")
    return f"<ul>{''.join(out)}</ul>"


def table(lines: list[str], app: str) -> str:
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    head = "".join(f'<th scope="col">{inline(c, app)}</th>' for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{inline(c, app)}</td>" for c in r) + "</tr>" for r in rows[2:])
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def convert(markdown: str, app: str) -> tuple[str, str]:
    """Return the page's own title and its body."""
    title, out = "", []
    for block in re.split(r"\n\s*\n", markdown.strip()):
        lines = block.split("\n")
        first = lines[0]
        if first.startswith("## "):
            assert len(lines) == 1, first
            out.append(f"<h2>{inline(first[3:], app)}</h2>")
        elif first.startswith("# "):
            assert len(lines) == 1 and not title, first
            title = first[2:]
        elif first.startswith("- "):
            out.append(bullets(lines, app))
        elif first.startswith("|"):
            out.append(table(lines, app))
        elif len(lines) > 1 and re.fullmatch(r"\*\*[^*]+\*\*", first):
            # A question on its own line, with the answer under it.
            out.append(f"<h3>{inline(first[2:-2], app)}</h3><p>{inline(' '.join(lines[1:]), app)}</p>")
        else:
            out.append(f"<p>{inline(' '.join(lines), app)}</p>")
    if not title:
        raise SystemExit(f"{app}: no title")
    return title, "\n".join(out)


def page(app: str, kind: str, markdown: str, footer: str) -> str:
    name, kinds = APPS[app]
    title, body = convert(markdown, app)
    if kind != "support":  # The apps' texts are plain here, so the link is added.
        body = body.replace("the support page", 'the <a href="../support/">support page</a>')
    full = f"{PAGE[kind]} · {name} · HacksNBytes"
    about = DESCRIPTION[kind].format(app=name)
    url = f"{SITE}/{app}/{kind}/"
    links = [f'<a href="../">{html.escape(name)}</a>'] + [
        f'<a href="../{k}/"{" aria-current=" + chr(34) + "page" + chr(34) if k == kind else ""}>{PAGE[k]}</a>' for k in kinds
    ]
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(full)}</title>"
        f'<meta name="description" content="{html.escape(about)}">'
        '<link rel="stylesheet" href="../../style.css">'
        f'<link rel="canonical" href="{url}">'
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">'
        '<meta property="og:type" content="website"><meta property="og:site_name" content="HacksNBytes">'
        f'<meta property="og:title" content="{html.escape(full)}">'
        f'<meta property="og:description" content="{html.escape(about)}">'
        f'<meta property="og:url" content="{url}">'
        f'<meta property="og:image" content="{SITE}/img/{app}-icon.png">'
        '<meta name="twitter:card" content="summary"><meta name="twitter:site" content="@hacksnbytes">'
        '</head>\n<body><div class="wrap"><a class="brand" href="../../">Hacks<b>N</b>Bytes</a>\n'
        f'<main class="doc"><h1>{inline(title, app)}</h1>\n{body}\n</main>\n'
        f'<nav class="doc-nav" aria-label="{html.escape(name)}">{" · ".join(links)}</nav>\n'
        f"{footer}</div></body></html>\n"
    )


def main() -> None:
    if len(sys.argv) != 4 or sys.argv[1] not in APPS or sys.argv[2] not in APPS[sys.argv[1]][1]:
        choices = "\n".join(f"  {app}: {', '.join(kinds)}" for app, (_, kinds) in APPS.items())
        raise SystemExit(f"{__doc__}\nApps and their pages:\n{choices}")
    app, kind, source = sys.argv[1:]
    text = pathlib.Path(source).read_text(encoding="utf-8")
    if "DATE NOT SET" in text:
        raise SystemExit(f"{source} still has no date. Put in today's date first.")
    footer = re.search(r"<footer>.*</footer>", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)[0]
    target = ROOT / app / kind / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page(app, kind, text, footer), encoding="utf-8")
    print("built", target.relative_to(ROOT))


main()
