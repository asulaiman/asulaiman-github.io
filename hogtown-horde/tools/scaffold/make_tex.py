# Textures for the scaffold build. python3 make_tex.py <polyhaven dir> <out dir>
# Inputs (Poly Haven, CC0, 1k): raw_plank_wall_diff_1k.jpg, oriented_strand_board_diff_1k.jpg
# Outputs: boards.jpg, hazard.jpg (OSB fascia with painted chevrons), hoard.jpg (OSB sheet, POST NO BILLS stencil),
#          signs.jpg (DANGER / SIDEWALK CLOSED / LOW CLEARANCE / CAUTION tape atlas), net.png (debris netting, alpha)
import sys, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
SRC, OUT = sys.argv[1], sys.argv[2]; random.seed(11)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'; F = lambda s: ImageFont.truetype(FB, s)

def grime(im, k=0.18, seed=1):  # soft blotches and a darker bottom edge: rain streaks and street dirt
    r = random.Random(seed); w, h = im.size; m = Image.new('L', (w, h), 255); d = ImageDraw.Draw(m)
    for _ in range(40): x, y, s = r.random() * w, r.random() * h, 8 + r.random() * w * 0.12; d.ellipse([x - s, y - s * 0.6, x + s, y + s * 0.6], fill=int(255 * (1 - k * r.random())))
    for x in range(0, w, 3):
        if r.random() < 0.25: d.line([x, h * r.random() * 0.5, x, h], fill=int(255 * (1 - k * 0.6 * r.random())), width=1)
    m = m.filter(ImageFilter.GaussianBlur(6)); return ImageChops.multiply(im.convert('RGB'), Image.merge('RGB', [m] * 3))

# scaffold boards: weathered pine, a touch greyer than the scan
b = Image.open(f'{SRC}/raw_plank_wall_diff_1k.jpg').convert('RGB').resize((512, 512), Image.LANCZOS)
b = ImageEnhance.Color(b).enhance(0.7); b = ImageEnhance.Brightness(b).enhance(0.92); b.save(f'{OUT}/boards.jpg', quality=82)

osb = Image.open(f'{SRC}/oriented_strand_board_diff_1k.jpg').convert('RGB').resize((512, 512), Image.LANCZOS)
osb = ImageEnhance.Color(osb).enhance(0.85)

# fascia: OSB strip (1.6 m x 0.4 m, tiles along its length) with 45-degree yellow/black chevrons, scuffed through to the board
hz = osb.crop((0, 0, 512, 128)).copy(); px = hz.load(); r = random.Random(3)
paint = Image.new('L', (512, 128), 0); pd = ImageDraw.Draw(paint)
for k in range(-4, 12): x = k * 64; pd.polygon([(x, 128), (x + 32, 128), (x + 32 + 128, 0), (x + 128, 0)], fill=255)  # black bands, period 64 px
wear = Image.new('L', (512, 128), 255); wd = ImageDraw.Draw(wear)
for _ in range(70): x, y, s = r.random() * 512, r.random() * 128, 0.6 + r.random() ** 3 * 3; wd.ellipse([x - s * 2, y - s, x + s * 2, y + s], fill=0)   # chips
for _ in range(90): x = r.random() * 512; y = r.choice([r.random() * 10, 128 - r.random() * 14]); s = 1 + r.random() * 3; wd.ellipse([x - s * 2.5, y - s, x + s * 2.5, y + s], fill=0)  # worn edges
for _ in range(10): x = r.random() * 512; y = 20 + r.random() * 90; wd.line([x, y, x + 20 + r.random() * 40, y + r.random() * 8 - 4], fill=0, width=1)  # scrapes
wear = wear.filter(ImageFilter.GaussianBlur(0.8))
yel, blk = Image.new('RGB', (512, 128), (226, 178, 24)), Image.new('RGB', (512, 128), (22, 22, 20))
painted = Image.composite(blk, yel, paint); hz = Image.composite(painted, hz, wear)
hz = grime(hz, 0.18, 4); hz.save(f'{OUT}/hazard.jpg', quality=84)

# hoarding sheet: 4 x 8 ft OSB (1.2 x 2.4 m) with a sprayed POST NO BILLS stencil and a paste-up torn off
ho = Image.new('RGB', (512, 1024)); ho.paste(osb, (0, 0)); ho.paste(osb.transpose(Image.FLIP_TOP_BOTTOM), (0, 512))
st = Image.new('L', (512, 1024), 0); sd = ImageDraw.Draw(st)
for i, t in enumerate(['POST NO', 'BILLS']):
    f = F(92); w = sd.textlength(t, font=f); sd.text(((512 - w) / 2, 330 + i * 104), t, font=f, fill=235)
for x in range(0, 512, 37): sd.line([x, 320, x, 560], fill=0, width=5)   # stencil bridges
st = st.rotate(-1.5, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.6))
ho = Image.composite(Image.new('RGB', ho.size, (18, 18, 20)), ho, st)
pd = ImageDraw.Draw(ho); pd.polygon([(60, 700), (300, 690), (310, 760), (250, 850), (70, 840)], fill=(196, 192, 180))  # scrap of a torn poster
pd.polygon([(80, 712), (290, 704), (296, 742), (84, 750)], fill=(40, 70, 140))
ho = grime(ho, 0.28, 9); ho.save(f'{OUT}/hoard.jpg', quality=82)

# sign atlas 1024 x 512
S = Image.new('RGB', (1024, 512), (240, 240, 236)); d = ImageDraw.Draw(S)
def ctext(box, t, size, fill):
    x0, y0, x1, y1 = box; f = F(size)
    while d.textlength(t, font=f) > (x1 - x0) * 0.9: size -= 2; f = F(size)   # shrink to fit
    w = d.textlength(t, font=f); bb = d.textbbox((0, 0), t, font=f)
    d.text(((x0 + x1 - w) / 2, (y0 + y1 - (bb[3] - bb[1])) / 2 - bb[1]), t, font=f, fill=fill)
d.rectangle([0, 0, 511, 511], fill=(242, 242, 238), outline=(20, 20, 20), width=10)             # DANGER, overhead work
d.rectangle([10, 10, 501, 170], fill=(16, 16, 16)); d.ellipse([46, 30, 466, 150], fill=(206, 24, 30)); ctext((46, 30, 466, 150), 'DANGER', 86, (255, 255, 255))
for i, t in enumerate(['OVERHEAD', 'WORK', 'KEEP OUT']): ctext((20, 196 + i * 100, 492, 286 + i * 100), t, 78 if i < 2 else 70, (16, 16, 16))
d.rectangle([512, 0, 1023, 191], fill=(240, 118, 28), outline=(16, 16, 16), width=8)              # SIDEWALK CLOSED
ctext((520, 14, 1016, 100), 'SIDEWALK CLOSED', 62, (16, 16, 16)); ctext((520, 100, 940, 176), 'USE OTHER SIDE', 50, (16, 16, 16))
d.polygon([(950, 118), (990, 138), (950, 158)], fill=(16, 16, 16)); d.rectangle([928, 131, 952, 145], fill=(16, 16, 16))
d.rectangle([512, 192, 1023, 383], fill=(246, 196, 0), outline=(16, 16, 16), width=8)             # LOW CLEARANCE
ctext((520, 204, 1016, 290), 'LOW CLEARANCE', 66, (16, 16, 16)); ctext((640, 290, 896, 372), '1.4 m', 64, (16, 16, 16))
for x in (580, 950): d.polygon([(x - 26, 300), (x + 26, 300), (x, 360)], fill=(16, 16, 16))
for y0 in (384, 448):                                                                                # CAUTION tape, tiles every 256 px
    d.rectangle([512, y0, 1023, y0 + 63], fill=(250, 214, 20)); d.rectangle([512, y0 + 3, 1023, y0 + 6], fill=(16, 16, 16)); d.rectangle([512, y0 + 57, 1023, y0 + 60], fill=(16, 16, 16))
    for x in (512, 768): ctext((x + 8, y0 + 8, x + 248, y0 + 56), 'CAUTION', 40, (16, 16, 16))
S = grime(S, 0.09, 5); S.save(f'{OUT}/signs.jpg', quality=86)

# debris netting: knitted HDPE, sheer between the ribs, 1 m per tile, with folds and grime so the repeat doesn't show
g = (236, 122, 44); N = Image.new('RGBA', (512, 512), g + (14,)); nd = ImageDraw.Draw(N)   # safety orange and mostly open: foes beyond the scaffold must read through it
for y in range(0, 512, 8): nd.line([0, y, 512, y], fill=g + (84,), width=2)
for x in range(0, 512, 8):
    for y in range(0, 512, 8): nd.line([x, y, x + 4, y + 4], fill=g + (44,), width=1); nd.line([x + 4, y + 4, x, y + 8], fill=g + (44,), width=1)
r = random.Random(8); sh = Image.new('L', (512, 512), 255); shd = ImageDraw.Draw(sh)
for _ in range(7): x = r.random() * 512; w = 6 + r.random() * 22; shd.rectangle([x - w, 0, x + w, 512], fill=int(150 + r.random() * 60))   # folds
for _ in range(25): x, y, s2 = r.random() * 512, r.random() * 512, 10 + r.random() * 50; shd.ellipse([x - s2, y - s2 * 0.5, x + s2, y + s2 * 0.5], fill=int(170 + r.random() * 60))
sh = sh.filter(ImageFilter.GaussianBlur(9)); rgb = ImageChops.multiply(N.convert('RGB'), Image.merge('RGB', [sh] * 3)); rgb.putalpha(N.getchannel('A')); N = rgb
N.save(f'{OUT}/net.png')
print('ok')
