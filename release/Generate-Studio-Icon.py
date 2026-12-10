"""Render the repository's geometric tunnel mark for Windows icon sizes."""
from pathlib import Path
from PIL import Image, ImageDraw

out = Path(__file__).resolve().parent.parent / 'ProstoKVN' / 'Assets'
scale = 32
im = Image.new('RGBA', (32 * scale, 32 * scale), (0, 0, 0, 0))
draw = ImageDraw.Draw(im)
def box(values): return tuple(round(v * scale) for v in values)
draw.rounded_rectangle(box((0, 0, 32, 32)), radius=8 * scale, fill='#6750C8')
width = round(2.4 * scale)
for left, top, right, bottom in [(7, 5, 25, 23), (12, 10, 20, 18)]:
    draw.arc(box((left, top, right, bottom)), 180, 360, fill='white', width=width)
    for x in (left, right):
        # Arc is drawn inside its bounding box; align the stems to its center.
        center_x = x + 1.2 if x == left else x - 1.2
        draw.line(box((center_x, 14, center_x, 24)), fill='white', width=width)
        draw.ellipse(box((center_x - 1.2, 22.8, center_x + 1.2, 25.2)), fill='white')
draw.ellipse(box((14.3, 24.3, 17.7, 27.7)), fill='white')
icon = im.resize((256, 256), Image.Resampling.LANCZOS)
icon.save(out / 'ProstoKVN.ico', sizes=[(16,16),(20,20),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
icon.save(out / 'ProstoKVN.png')
print('Generated multi-resolution ProstoKVN icon')
