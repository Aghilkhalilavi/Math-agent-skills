#!/usr/bin/env python3
"""Build a portable Skill ZIP from the single canonical project files."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

def package_files(root):
    roots = ('assets','references','scripts','schemas','tests','diagrams','examples','agents','evals')
    top = ('SKILL.md','CHANGELOG.md','.chktexrc','requirements-core.txt')
    paths = [root / n for n in top] + sorted(root.glob("QA-*.md"))
    for folder in roots:
        for p in (root / folder).rglob('*'):
            if not p.is_file() or any(x in p.relative_to(root).parts for x in ('__pycache__','build')) or p.suffix.lower()=='.pyc':
                continue
            if p.suffix.lower() in ('.ttf','.otf','.woff','.woff2'):
                allowed = root / 'assets/templates/math-education-template/fonts'
                if p.parent != allowed or p.name not in {'XB Niloofar.ttf','XB NiloofarBd.ttf','XB NiloofarIt.ttf','XB NiloofarBdIt.ttf'}:
                    continue
                if not (allowed/'OFL.txt').is_file():
                    raise ValueError('Missing OFL for bundled fonts')
            paths.append(p)
    return sorted(p.relative_to(root).as_posix() for p in paths)



def read_skill_version(skill_file: Path) -> str:
    text = skill_file.read_text(encoding="utf-8")
    match = re.search(r"(?m)^  version:\s*[\"']?([0-9]+\.[0-9]+\.[0-9]+)[\"']?\s*$", text)
    if not match:
        raise ValueError("could not read semantic version from SKILL.md metadata")
    return match.group(1)



def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        version = read_skill_version(root / "SKILL.md")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    output = args.output or (root / "dist" / f"project-aware-agent-v{version}.zip")
    output.parent.mkdir(parents=True, exist_ok=True)
    FILES = package_files(root)
    missing = [name for name in FILES if not (root / name).is_file() or any(q.is_symlink() for q in (root / name).parents if q != root and q.is_relative_to(root)) or (root / name).is_symlink()]
    if missing:
        parser.error("missing package files: " + ", ".join(missing))

    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        readme = ZipInfo("README.md", date_time=(2026, 1, 1, 0, 0, 0))
        readme.compress_type = ZIP_DEFLATED
        readme.create_system = 3
        readme.external_attr = 0o100644 << 16
        archive.writestr(readme, (root / "README.md").read_bytes())
        for name in FILES:
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            mode = 0o100755 if name.endswith((".sh", ".py")) else 0o100644
            info.external_attr = mode << 16
            archive.writestr(info, (root / name).read_bytes())
    print(f"Created {output} ({output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
