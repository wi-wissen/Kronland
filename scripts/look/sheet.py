"""Contact sheet of comparison pictures: python3 scripts/look/sheet.py out.jpg <columns> <width of a picture> a.png b.png …  ("label=file" adds a caption)"""
import sys
from PIL import Image, ImageDraw, ImageFont

out, cols, width, *files = sys.argv[1:]
cols, width = int(cols), int(width)
cells = []
for f in files:
    label, _, path = f.rpartition('=')
    im = Image.open(path).convert('RGB')
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    if label:
        d, font = ImageDraw.Draw(im), ImageFont.load_default(size=max(12, width // 36))
        box = d.textbbox((8, 6), label, font=font)
        d.rectangle((box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4), fill=(20, 20, 20))
        d.text((8, 6), label, font=font, fill=(255, 255, 255))
    cells.append(im)
h = max(c.height for c in cells)
sheet = Image.new('RGB', (cols * (width + 4) - 4, -(-len(cells) // cols) * (h + 4) - 4), (20, 20, 20))
for i, c in enumerate(cells):
    sheet.paste(c, (i % cols * (width + 4), i // cols * (h + 4)))
sheet.save(out, quality=88)
