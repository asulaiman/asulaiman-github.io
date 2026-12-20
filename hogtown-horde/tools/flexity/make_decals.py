# Decal atlas for the Flexity build: TTC wordmark (plain text, not the official logo art), fleet numbers, door button.
from PIL import Image, ImageDraw, ImageFont
import sys
W, H = 512, 256; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
d.rounded_rectangle((14, 22, 242, 106), radius=18, fill=(218, 31, 38, 255), outline=(255, 255, 255, 255), width=5)
d.text((128, 64), 'TTC', font=ImageFont.truetype(B, 58), fill=(255, 255, 255, 255), anchor='mm')
f2 = ImageFont.truetype(B, 64)
d.text((384, 64), '4412', font=f2, fill=(20, 20, 22, 255), anchor='mm')
d.text((128, 192), '4412', font=f2, fill=(245, 245, 245, 255), anchor='mm')
d.rounded_rectangle((300, 150, 470, 234), radius=10, fill=(28, 30, 32, 255)); d.ellipse((350, 160, 420, 226), fill=(40, 170, 90, 255)); d.ellipse((365, 175, 405, 211), fill=(230, 240, 235, 255))
im.save(sys.argv[1] if len(sys.argv) > 1 else 'decals.png')
