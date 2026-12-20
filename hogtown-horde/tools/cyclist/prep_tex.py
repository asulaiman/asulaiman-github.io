# Rocketbox TGAs -> the rider's textures: python3 prep_tex.py <Textures dir> <out dir>
import sys, glob, os
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
SIZE = {'body': 640, 'head': 384, 'opacity': 256}
for f in sorted(glob.glob(src + '/*.tga')):
    part, kind = os.path.basename(f)[:-4].split('_')[1:3]
    if kind == 'specular' or part not in SIZE: continue
    im = Image.open(f)
    if kind == 'color' and part == 'opacity': im.convert('RGBA').resize((SIZE[part],) * 2, Image.LANCZOS).save(f'{out}/{part}.png', optimize=True)
    elif kind == 'color': im.convert('RGB').resize((SIZE[part],) * 2, Image.LANCZOS).save(f'{out}/{part}.jpg', quality=86)
    elif kind == 'normal' and part != 'opacity': im.convert('RGB').resize((SIZE[part] * 3 // 4,) * 2, Image.LANCZOS).save(f'{out}/{part}_nor.jpg', quality=88)
print(sorted(os.listdir(out)))
