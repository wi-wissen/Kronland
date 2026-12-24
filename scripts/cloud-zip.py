#!/usr/bin/env python3
"""Packs what a cloud session needs from assets-src/: concept images of figures and buildings plus the small text files.

  python cloud-zip.py                       everything -> cloud-1.zip, cloud-2.zip ... (each below 25 MB)
  python cloud-zip.py characters            only one folder
  python cloud-zip.py --src D:/x/assets-src if the folder is somewhere else

Needs nothing but Python. On Windows the images are shrunk with built-in means (PowerShell); elsewhere, or if that
fails, they go in unchanged and the archives get larger. Only reads assets-src/, never changes it."""
import argparse
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

LIMIT = 25_000_000
TEXT = {'.json', '.md', '.txt'}
IMAGES = {'sheet.png', 'concept.png', 'style-house.webp'}

# Reads "source|target" lines, writes JPEG files on a white ground. The list is UTF-8 so that any folder name works.
SHRINK = r'''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$opt = New-Object System.Drawing.Imaging.EncoderParameters(1)
$opt.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]92)
foreach ($line in [System.IO.File]::ReadAllLines($env:CLOUD_ZIP_LIST)) {
  $p = $line.Split('|')
  try {
    $a = [System.Drawing.Image]::FromFile($p[0])
    $b = New-Object System.Drawing.Bitmap($a.Width, $a.Height, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($b)
    $g.Clear([System.Drawing.Color]::White)
    $g.DrawImage($a, 0, 0, $a.Width, $a.Height)
    $b.Save($p[1], $codec, $opt)
    $g.Dispose(); $b.Dispose(); $a.Dispose()
  } catch { Write-Output ('not shrunk: ' + $p[0]) }
}
'''


def find_source():
    here = Path(__file__).resolve().parent
    for base in (Path.cwd(), here, *here.parents):
        for p in (base, base / 'assets-src'):
            if (p / 'characters').is_dir():
                return p
    return None


def collect(src, parts):
    """All text files, and the current concept image of each figure and building (no older drafts)."""
    out = []
    for f in sorted(src.rglob('*')):
        rel = f.relative_to(src)
        if not f.is_file() or (parts and rel.parts[0] not in parts and len(rel.parts) > 1):
            continue
        if f.suffix.lower() in TEXT and f.stat().st_size < 5_000_000:
            out.append(f)
        elif f.name in IMAGES and len(rel.parts) <= 3:
            out.append(f)
    return out


def shrink(files, tmp):
    """source -> smaller JPEG, for those that worked."""
    jobs = {f: Path(tmp) / f'{i}.jpg' for i, f in enumerate(files) if f.suffix == '.png'}
    if os.name != 'nt' or not jobs:
        return {}
    listing = Path(tmp) / 'list.txt'
    listing.write_text('\n'.join(f'{a}|{b}' for a, b in jobs.items()), encoding='utf-8')
    script = Path(tmp) / 'shrink.ps1'
    script.write_text(SHRINK, encoding='utf-8')
    print(f'Verkleinere {len(jobs)} Bilder, das dauert ein paar Minuten ...', flush=True)
    try:
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script)],
                       env={**os.environ, 'CLOUD_ZIP_LIST': str(listing)}, check=False)
    except OSError as e:
        print(f'Verkleinern ging nicht ({e}), die Bilder kommen unveraendert hinein.')
    return {a: b for a, b in jobs.items() if b.is_file() and 0 < b.stat().st_size < a.stat().st_size}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('parts', nargs='*', help='folders under assets-src (default: all)')
    ap.add_argument('--src', type=Path)
    ap.add_argument('--out', type=Path, default=Path.cwd())
    a = ap.parse_args()
    src = a.src or find_source()
    if not src or not src.is_dir():
        sys.exit('assets-src nicht gefunden. Bitte in den Kronland-Ordner legen oder --src <Ordner> angeben.')
    src = src.resolve()
    files = collect(src, a.parts)
    images = [f for f in files if f.suffix.lower() not in TEXT]
    if not files:
        sys.exit('Nichts zum Packen gefunden.')
    made = []
    with tempfile.TemporaryDirectory() as tmp:
        small = shrink(images, tmp)
        z, size = None, 0
        for f in files:
            data = small.get(f, f)
            n = data.stat().st_size
            if z is None or size + n > LIMIT:
                if z:
                    z.close()
                made.append(a.out / f'cloud-{len(made) + 1}.zip')
                z, size = zipfile.ZipFile(made[-1], 'w', zipfile.ZIP_DEFLATED), 0
            z.write(data, f.relative_to(src).with_suffix(data.suffix).as_posix())
            size += n
        z.close()
    print(f'{len(images)} Bilder ({len(small)} verkleinert), {len(files) - len(images)} Textdateien')
    for m in made:
        print(f'  {m}  {m.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
    if os.name == 'nt' and not sys.argv[1:]:
        input('Fertig. Eingabetaste zum Schliessen.')
