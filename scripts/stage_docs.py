"""Stage tracked course Markdown files into _docs_build/ for MkDocs strict builds.

Rewrites repo-relative links to non-Markdown artifacts (directories, Python scripts,
SQL, notebooks, lab files) to GitHub blob/tree URLs so the published GitHub Pages
site has zero broken internal links while keeping README.md unchanged for GitHub.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_docs_build"
REPO_URL = "https://github.com/Goliath-Research/GoliathApp-Enterprise-Concepts"

_LINK_RE = re.compile(r"(\[[^\]]*\]\()([^)#]+)(#[^)]*)?(\))")


def _rewrite_links(text: str, rel_dir: Path) -> str:
    def replace(match: re.Match[str]) -> str:
        prefix, target, anchor, suffix = match.groups()
        anchor = anchor or ""
        if target.startswith(("http://", "https://", "mailto:", "data:")):
            return match.group(0)
        decoded = unquote(target)
        resolved = (ROOT / rel_dir / decoded).resolve()
        try:
            rel_repo = resolved.relative_to(ROOT)
        except ValueError:
            return match.group(0)

        rel_posix = rel_repo.as_posix()
        if rel_posix == "README.md":
            new_target = ("../" * len(rel_dir.parts)) + "index.md"
            return f"{prefix}{new_target}{anchor}{suffix}"
        if resolved.is_file() and resolved.suffix.lower() == ".md":
            return match.group(0)
        if resolved.is_dir():
            return f"{prefix}{REPO_URL}/tree/main/{rel_posix.replace(' ', '%20')}{anchor}{suffix}"
        if resolved.is_file():
            return f"{prefix}{REPO_URL}/blob/main/{rel_posix.replace(' ', '%20')}{anchor}{suffix}"
        return match.group(0)

    return _LINK_RE.sub(replace, text)


def stage() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    # Top-level README -> index.md
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    (OUT / "index.md").write_text(_rewrite_links(readme, Path(".")), encoding="utf-8")

    # Module Markdown files
    for md in sorted(ROOT.glob("[0-9]* - */*.md")):
        rel = md.relative_to(ROOT)
        dest = OUT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        content = md.read_text(encoding="utf-8")
        dest.write_text(_rewrite_links(content, rel.parent), encoding="utf-8")

    # Copy shared Goliath stylesheet into staged docs
    css_src = ROOT / "docs_assets" / "stylesheets" / "goliath.css"
    if css_src.is_file():
        css_dest = OUT / "stylesheets" / "goliath.css"
        css_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(css_src, css_dest)

    count = sum(1 for _ in OUT.rglob("*.md"))
    print(f"Staged {count} Markdown pages into {OUT}")


if __name__ == "__main__":
    stage()
