"""Verifica os links relativos dos arquivos Markdown (links externos não são acessados)."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
IGNORED = {"dbt_packages", "target", ".venv"}


def broken_links(root: Path) -> list[str]:
    broken = []
    for document in root.rglob("*.md"):
        if IGNORED & set(document.relative_to(root).parts):
            continue
        for target in LINK.findall(document.read_text(encoding="utf-8")):
            path = target.split("#")[0]
            if not path or "://" in target or target.startswith("mailto:"):
                continue
            if not (document.parent / path).exists():
                broken.append(f"{document.relative_to(root)}: {target}")
    return broken


if __name__ == "__main__":
    problems = broken_links(ROOT)
    print("\n".join(problems) or "Links relativos OK")
    sys.exit(1 if problems else 0)
