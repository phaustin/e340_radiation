"""Make a copy of the built book that opens straight from disk, without a web server.

Jupyter Book writes links such as /_assets/x.css, which only work on a server. This copies
_build/html to _build/offline with links relative to each page. The scripts are removed
because browsers won't load them from disk, so search and other interactive parts don't work.
"""

import os
import re
import shutil
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parent.parent / "_build"
SOURCE, TARGET = BUILD / "html", BUILD / "offline"
LINK = re.compile(r'\b(src|href)="/(?!/)([^"#?]*)([^"]*)"')
SCRIPT = re.compile(r"<script\b.*?</script>", re.DOTALL)
PRELOAD = re.compile(r'<link\b[^>]*rel="modulepreload"[^>]*>')


def make_page(page):
    missing = []

    def relative(match):
        attribute, address, rest = match.groups()
        target = SOURCE / address
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            missing.append("/" + address)
            return match.group(0)
        path = Path(os.path.relpath(target, page.parent)).as_posix()
        return f'{attribute}="{path}{rest}"'

    html = PRELOAD.sub("", SCRIPT.sub("", page.read_text(encoding="utf-8")))
    output = TARGET / page.relative_to(SOURCE)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(LINK.sub(relative, html), encoding="utf-8")
    return missing


def main():
    pages = sorted(SOURCE.rglob("*.html"))
    if not pages:
        sys.exit(f"No pages in {SOURCE}. Build the book first.")
    if TARGET.exists():
        shutil.rmtree(TARGET)
    shutil.copytree(SOURCE, TARGET, ignore=shutil.ignore_patterns("*.js", "*.json", "*.html"))
    problems = [f"{p.relative_to(SOURCE)}: {link}" for p in pages for link in make_page(p)]
    print(f"{len(pages)} pages. Open {TARGET / 'index.html'}")
    if problems:
        sys.exit("Links with no matching file:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    main()
