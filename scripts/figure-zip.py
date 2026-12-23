#!/usr/bin/env python3
"""Packs only the files a cloud session needs to repair figures: the concept sheet and the small text files.

  python scripts/figure-zip.py                 every figure  -> figures.zip
  python scripts/figure-zip.py orrin taran     only these    -> figures.zip
  python scripts/figure-zip.py orrin --out orrin.zip

Reads assets-src/characters/ (only on the maintainer's machine). With Pillow (pip install pillow) the sheets are
stored as WebP, about a tenth of the size; without it the PNG files go in unchanged."""
import argparse
import io
import sys
import zipfile
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / 'assets-src' / 'characters'
TEXT = ('concept.json', 'spec.json', 'job.json')

try:
    from PIL import Image
except ImportError:
    Image = None


def sheet(path):
    """Name and bytes of the sheet inside the archive."""
    if Image is None:
        return path.name, path.read_bytes()
    out = io.BytesIO()
    with Image.open(path) as im:
        im.convert('RGB').save(out, 'WEBP', quality=92, method=6)
    return path.with_suffix('.webp').name, out.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('figures', nargs='*', help='folder names under assets-src/characters (default: all)')
    ap.add_argument('--src', type=Path, default=SRC)
    ap.add_argument('--out', type=Path, default=Path('figures.zip'))
    a = ap.parse_args()
    if not a.src.is_dir():
        sys.exit(f'{a.src} is missing: the raw files only exist on the maintainer\'s machine (docs/ROHDATEIEN.md).')
    names = a.figures or sorted(p.name for p in a.src.iterdir() if (p / 'sheet.png').is_file())
    count, before = 0, 0
    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in names:
            d = a.src / n
            if not (d / 'sheet.png').is_file():
                print(f'skipped {n}: no sheet.png')
                continue
            before += sum(f.stat().st_size for f in d.rglob('*') if f.is_file())
            name, data = sheet(d / 'sheet.png')
            z.writestr(f'{n}/{name}', data)
            for t in TEXT:
                if (d / t).is_file():
                    z.write(d / t, f'{n}/{t}')
            count += 1
    print(f'{count} figures, {before / 1e6:.1f} MB in the folders -> {a.out} {a.out.stat().st_size / 1e6:.1f} MB')
    if Image is None:
        print('Tip: "pip install pillow" makes the archive about ten times smaller.')


if __name__ == '__main__':
    main()
