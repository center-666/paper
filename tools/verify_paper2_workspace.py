"""Read-only validation of paper2 navigation, Git identity, and migrated files."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=ROOT, text=True, encoding="utf8").strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_structure():
    catalog = json.loads((ROOT / "paper2_workspace/catalog.json").read_text(encoding="utf8"))
    entries = [catalog[key] for key in ("entry", "maintenance", "development_log", "manuscript", "manuscript_word", "manuscript_pdf", "research_timeline")]
    entries += catalog["manuscript_build_entries"]
    for category in catalog["categories"]:
        entries += [category["page"], *category["roots"], *category["entries"]]
    assert all((ROOT / entry).exists() for entry in entries), [entry for entry in entries if not (ROOT / entry).exists()]
    documents = [ROOT / "README.md", ROOT / catalog["entry"], ROOT / catalog["maintenance"], ROOT / catalog["development_log"], ROOT / catalog["research_timeline"]]
    documents += [ROOT / category["page"] for category in catalog["categories"]]
    links = 0
    for document in documents:
        for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", document.read_text(encoding="utf8")):
            target = unquote(match.group(1).strip("<>")).split("#", 1)[0]
            if not target or target.startswith(("https://", "http://", "mailto:")):
                continue
            assert (document.parent / target).exists(), (str(document.relative_to(ROOT)), target)
            links += 1
    assert (ROOT / ".git").is_dir(), "Expected independent Git metadata"
    assert git("remote", "get-url", "origin") == "https://github.com/center-666/paper.git"
    assert git("branch", "--show-current") == catalog["active_branch"]
    return dict(category_pages=len(catalog["categories"]), referenced_entries=len(entries),
                relative_links_checked=links, head=git("rev-parse", "HEAD"),
                branch=catalog["active_branch"], independent_git=True)


def check_migration():
    local = ROOT / "paper2_workspace/local_only"
    inventory = json.loads((local / "migration_inventory.json").read_text(encoding="utf8"))
    for entry in inventory["copies"]:
        destination = ROOT / entry["destination"]
        assert destination.is_file(), entry["destination"]
        assert digest(destination) == entry["sha256"], entry["destination"]
    historical = json.loads((local / "historical_worktree_index.json").read_text(encoding="utf8"))
    for entry in historical:
        assert digest(ROOT / entry["stored"]) == entry["sha256"], entry["stored"]
    return dict(copied_files_checked=len(inventory["copies"]),
                historical_provenance_checked=len(historical), copied_bytes=inventory["all_copied_bytes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--migration", action="store_true")
    args = parser.parse_args()
    result = check_structure()
    if args.migration:
        result["migration"] = check_migration()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
