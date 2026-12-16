"""Prévia de 4 fontes para a parte final (frase na cirurgia + "Mas agora, como cirurgiã.")."""
import subprocess, io, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
M = '/home/user/Insta/material'; FD = os.path.dirname(os.path.abspath(__file__)) + '/fonts/'
W, H = 1080, 1920
WARM = 'colorbalance=rs=.05:gs=.01:bs=-.06:rm=.04:bm=-.05,eq=brightness=-0.02:saturation=1.22:contrast=1.04'
def grab(f, t, extra=''):
    b = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', f, '-frames:v', '1', '-vf',
                                 extra + f'scale={W}:{H},' + WARM, '-f', 'image2pipe', '-vcodec', 'png', '-'])
    return Image.open(io.BytesIO(b)).convert('RGBA')
op = grab(M + '/lote06/68.mov', 2.5); touca = grab(M + '/lote05/65.mov', 3.0)
def font(name, size, wght=None):
    f = ImageFont.truetype(FD + name, size)
    if wght:
        try: f.set_variation_by_axes([wght] if 'opsz' not in name else [11, wght])
        except Exception: pass
    return f
OPTS = [
    ('1 Montserrat', lambda s: font('Montserrat[wght].ttf', s, 300), True, 10),
    ('2 Cormorant', lambda s: font('CormorantGaramond[wght].ttf', s, 500), False, 0),
    ('3 EB Garamond', lambda s: font('EBGaramond[wght].ttf', s, 400), False, 0),
    ('4 Instrument reta', lambda s: font('InstrumentSerif-Regular.ttf', s), False, 0),
]
def draw_lines(im, lines, fnt, cy, track, gap):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    hs = [fnt.getbbox(l)[3] - fnt.getbbox(l)[1] for l in lines]; y = cy - (sum(hs) + gap * (len(lines) - 1)) / 2
    for l, h in zip(lines, hs):
        wid = sum(fnt.getlength(c) + track for c in l) - track; x = (W - wid) / 2
        for c in l:
            d.text((x, y - fnt.getbbox(l)[1]), c, font=fnt, fill='white'); x += fnt.getlength(c) + track
        y += h + gap
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .55)))
    im.alpha_composite(sh); im.alpha_composite(lay)
grad = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ga = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(ga)
for y in range(int(H * .42)): gd.line([(0, y), (W, y)], fill=int(185 * (1 - y / (H * .42)) ** 1.2))
grad.putalpha(ga)
cols = []
for name, mk, upper, track in OPTS:
    a = op.copy(); a.alpha_composite(grad); b = touca.copy(); b.alpha_composite(grad)
    ph = ['75 dias para continuar', 'vestindo a minha', 'roupa mais cara...']; fi = ['Mas agora,', 'como cirurgiã.']
    if upper: ph = [l.upper() for l in ph]; fi = [l.upper() for l in fi]
    draw_lines(a, ph, mk(62 if upper else 92), H * .15, track, 24)
    draw_lines(b, fi, mk(84 if upper else 128), H * .15, track, 18)
    col = Image.new('RGB', (W, H * 2 + 140), 'white'); col.paste(a.convert('RGB'), (0, 140)); col.paste(b.convert('RGB'), (0, H + 140))
    ImageDraw.Draw(col).text((30, 20), name, fill='black', font=ImageFont.truetype(FD + 'Montserrat[wght].ttf', 90))
    cols.append(col.resize((W // 3, (H * 2 + 140) // 3), Image.LANCZOS))
sheet = Image.new('RGB', (len(cols) * (W // 3 + 20), cols[0].height), 'white')
for i, c in enumerate(cols): sheet.paste(c, (i * (W // 3 + 20), 0))
sheet.save(M + '/opcoes_fonte_final.jpg', quality=88)
