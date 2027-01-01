#!/usr/bin/env python3
"""Build a self-contained document ZIP from the bundled original Noto OFL families.

No installations, network, or symlinks. Never overwrite an existing output.
"""
from pathlib import Path
import argparse, hashlib, zipfile

ROOT = Path(__file__).resolve().parents[1]
DOC = ("agent-vs-skill-math.tex", "agent-vs-skill-math.pdf", "BUILD.txt")
FONTS = ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf",
         "NotoSans-Regular.ttf", "NotoSans-Bold.ttf", "NotoSans-Italic.ttf",
         "NotoSans-BoldItalic.ttf", "NotoSansMono-Regular.ttf", "NotoSansMono-Bold.ttf",
         "NOTO-LICENSE.txt", "SOURCE.txt")

def export(output: Path) -> None:
    canonical = ROOT / "document/fonts"
    files = [(ROOT / "document" / name, name) for name in DOC]
    files += [(canonical / name, f"fonts/{name}") for name in FONTS]
    # Require known, complete inputs from the bundle; no traversal or external file reads.
    for path, _ in files:
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing or nonlocal bundle input: {path.name}")
    contents = [(name, path.read_bytes()) for path, name in files]
    checksum = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name,data in sorted(contents))
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=7) as z:
        for name,data in contents:
            z.writestr(name,data)
        z.writestr("SHA256SUMS",checksum)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new .zip file")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".zip":
        parser.error("output must end in .zip")
    try:
        export(args.output)
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    print(args.output)

if __name__ == "__main__":
    main()
