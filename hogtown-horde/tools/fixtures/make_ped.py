# pedestrian signal faces: orange hand (left half) and white walking person (right half), on black; emissive in game
# python3 make_ped.py ped.png
import sys
from PIL import Image, ImageDraw
im = Image.new('RGBA', (256, 128), (8, 8, 9, 255)); d = ImageDraw.Draw(im)
o = (255, 140, 30, 255); w = (235, 240, 245, 255)
d.rounded_rectangle((44, 52, 88, 104), radius=10, fill=o)
for x, h in [(44, 30), (56, 22), (68, 24), (80, 32)]: d.rounded_rectangle((x, h, x + 9, 64), radius=4, fill=o)
d.rounded_rectangle((86, 60, 100, 92), radius=6, fill=o)
d.ellipse((182, 18, 200, 36), fill=w); d.line((190, 40, 186, 72), fill=w, width=10); d.line((188, 46, 172, 62), fill=w, width=7); d.line((188, 46, 206, 58), fill=w, width=7)
d.line((186, 72, 172, 104), fill=w, width=9); d.line((186, 72, 202, 102), fill=w, width=9)
im.save(sys.argv[1] if len(sys.argv) > 1 else 'ped.png')
