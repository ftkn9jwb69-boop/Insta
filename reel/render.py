"""Monta o reel da contagem regressiva da residência.

Uso: python3 render.py [saida.mp4]
Lê o material de ../material (fora do git) e gera vídeo 1080x1920 30fps com som.
"""
import os, sys, subprocess, random, math, wave
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter, ImageEnhance

M = '/home/user/Insta/material'
TMP = '/tmp/claude-0/s/309191132460/scratchpad/render'
os.makedirs(TMP, exist_ok=True)
# --sem-titulo: abre direto no contador (1.095), sem "Essa é minha arte."
SHOW_TITLE = '--sem-titulo' not in sys.argv
_args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = _args[0] if _args else M + ('/reel_final.mp4' if SHOW_TITLE else '/reel_final_sem_titulo.mp4')
W, H, FPS = 1080, 1920, 30
SR = 44100

TOTAL_DAYS, FINAL_DAYS = 1095, 74   # 16/12/2026 -> 1/3/2027: 15 + 31 + 28
FD = os.path.dirname(os.path.abspath(__file__)) + '/fonts/'
FSERIF = FD + 'InstrumentSerif-Regular.ttf'
FITAL = FD + 'InstrumentSerif-Italic.ttf'

def path(n):
    for lote in sorted(os.listdir(M)):
        d = os.path.join(M, lote)
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.split('.')[0] == f'{n:02d}' or f.split('.')[0] == str(n):
                return os.path.join(d, f)
    raise FileNotFoundError(n)

# ---------------------------------------------------------------- material
# (número, crop normalizado l,t,r,b) — crops escondem campo operatório/pacientes
CROPS = {
    5: (0, 0, 1, .45), 14: (0, 0, 1, .5),   # 35 agora vai inteira, a pedido
    37: (.3, .12, 1, .62), 38: (0, .2, 1, .75), 50: (0, .25, 1, .7),
    58: (0, 0, 1, .44), 61: (0, 0, .68, 1), 63: (0, .08, 1, .74),
    64: (0, .12, 1, .56),
    74: (0, 0, 1, .55),   # só rostos e mãos, sem as alças
}
# vídeos dentro do mosaico: (n, início s, crop)
VIDS = {29: (0.3, None), 31: (1.0, None), 47: (0.0, None), 48: (0.4, None),
        59: (0.0, None), 16: (1.15, (.05, .12, .95, .62)), 78: (7.4, None), 66: (0.0, None)}
SPEED = {16: .6, 66: .5}   # olho marejando em câmera lenta
# seleção da v2 (escolhida pela autora), fotos e vídeos intercalados
# 70 -> 36 (balões de luva) sempre juntas e nessa ordem
# todas as fotos dos arquivos de 15/12 e 16/12 entram no vídeo
# 19 saiu (no lugar dela, a 55); entram 60, 63 e o vídeo 66
ORDER = [31, 71, 69, 8, 4, 5, 70, 36, 16, 75, 10, 29, 55, 7, 9, 26, 27, 34, 35, 47,
         54, 37, 66, 76, 72, 60, 38, 40, 79, 48, 77, 42, 73, 57, 78, 59, 63, 74, 61, 62, 64]
# a foto seguinte entra por cima de parte desta (desloc. x, y em fração da tela)
COVER = {36: (70, .22, .16)}
# aparecem sozinhas e maiores, centralizadas; as seguintes entram por cima delas
FEATURED = {31, 8, 47, 40, 79, 59, 62, 64}
# entram inclinadas, em diagonal, logo depois da 8: (graus, x, y em fração da tela)
# escadinha em diagonal: 8 no alto à esquerda, 4 no meio, 5 embaixo à direita (x, y do canto)
CASCADE = {8: (.03, .03), 4: (.23, .30), 5: (.41, .58)}
# fim da contagem: três fotos na horizontal empilhadas (64 fica, 71 e 69 entram embaixo)
STACK = {}   # a 64 fecha sozinha
LONG = {59: 0.85, 79: 0.5}   # a 79 cai na pausa da música e fica ~2 s   # 79: operando com a minha R-   # fica mais tempo na tela

# 60: nome de outra médica bordado no gorro
BLURS = {60: [(.62, .28, .86, .41)]}

def load_img(n):
    im = ImageOps.exif_transpose(Image.open(path(n))).convert('RGB')
    c = CROPS.get(n)
    for b in BLURS.get(n, []):   # desfoca nomes de terceiros
        w, h = im.size; box = (int(b[0]*w), int(b[1]*h), int(b[2]*w), int(b[3]*h))
        im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(w * .012)), box)
    if c:
        w, h = im.size
        im = im.crop((int(c[0]*w), int(c[1]*h), int(c[2]*w), int(c[3]*h)))
    return im

def load_vid_frames(n, start, crop, dur, width):
    f = path(n)
    vf = []
    if crop:
        vf.append(f'crop=iw*{crop[2]-crop[0]}:ih*{crop[3]-crop[1]}:iw*{crop[0]}:ih*{crop[1]}')
    vf.append(f'scale={width}:-2')
    probe = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(dur), '-i', f,
                                     '-vf', ','.join(vf) + ',fps=30', '-frames:v', '1', '-f', 'image2pipe',
                                     '-vcodec', 'png', '-'])
    import io
    w0, h0 = Image.open(io.BytesIO(probe)).size
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(dur), '-i', f,
                                   '-vf', ','.join(vf) + ',fps=30', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    arr = np.frombuffer(raw, np.uint8).reshape(-1, h0, w0, 3)
    return [Image.fromarray(a) for a in arr]

# ---------------------------------------------------------------- timeline
# Tiques medidos em "FRAGMENTS – Airmow" (segundos desde o 0:00 da música):
# 1ª onda desacelerando 1,12–7,28; batida forte 7,97; 2ª onda até 11,21.
SONG_TICKS = [1.12, 1.23, 1.27, 1.32, 1.38, 1.44, 1.49, 1.55, 1.61, 1.68, 1.75, 1.82, 1.90, 1.97,
              2.05, 2.14, 2.24, 2.33, 2.43, 2.54, 2.65, 2.78, 2.91, 3.05, 3.19, 3.35, 3.53, 3.71,
              3.92, 4.14, 4.40, 4.66, 4.96, 5.31, 5.70, 6.15, 6.67, 7.28, 7.97, 8.15, 8.22, 8.31,
              8.39, 8.48, 8.59, 8.68, 8.77, 8.99, 9.10, 9.23, 9.35, 9.48, 9.63, 9.78, 9.97, 10.12,
              10.53, 10.78, 10.91, 11.21,
              # depois dos 12 s (2ª gravação, começa em 0:12,75): batidas, depois rufar até ~18,2
              12.98, 13.37, 13.70, 14.06, 14.41, 14.78, 15.16, 15.25, 15.50, 15.58, 15.66, 15.75,
              15.84, 16.02, 16.12, 16.20, 16.29, 16.38, 16.49, 16.59, 16.71, 16.80, 16.91, 17.01,
              17.14, 17.24, 17.36, 17.51, 17.60, 17.74, 17.87, 18.01, 18.16]
SONG_DROP = 7.97
T_TITLE_END = 1.08         # "Essa é minha arte."
T_CD_START = SONG_TICKS[0]
T_CD_END = SONG_TICKS[-1]  # chega em 75 no último tique
T_HOLD_END = 18.6          # segura o 75, logo entra ela operando
OP_START = 0.5             # vídeo 68: ela nítida operando
OP_DUR = 4.6
WARM = 'colorbalance=rs=.05:gs=.01:bs=-.06:rm=.04:bm=-.05,eq=brightness=-0.02:saturation=1.22:contrast=1.04'
T_OP_END = T_HOLD_END + OP_DUR
TOUCA_DUR = 3.2
T_END = T_OP_END + TOUCA_DUR + 0.5   # congela o último quadro um pouco
EYE_AT_FRAC = 9      # olho agora é quadrinho do mosaico, sem pausa
EYE_PAUSE = 1.6

def make_ticks():
    ticks, t, eye_t = [], T_CD_START, None
    span = T_CD_END - T_CD_START - EYE_PAUSE
    prog = 0.0
    while True:
        ticks.append(t)
        u = min(prog / span, 1)
        dt = 0.06 + 0.52 * u ** 2.4
        if eye_t is None and u >= EYE_AT_FRAC:
            eye_t = t + dt
            t += dt + EYE_PAUSE
        else:
            t += dt
        prog += dt
        if t >= T_CD_END - 0.01:
            break
    ticks.append(T_CD_END)
    return ticks, eye_t

TICKS, EYE_T = list(SONG_TICKS), None
NT = len(TICKS)
COUNT_AT = [round(TOTAL_DAYS - (TOTAL_DAYS - FINAL_DAYS) * (i / (NT - 1)) ** 0.85) for i in range(NT)]
COUNT_AT[-1] = FINAL_DAYS

def counter_value(t):
    if t < TICKS[0]:
        return TOTAL_DAYS
    i = max(k for k, tk in enumerate(TICKS) if tk <= t)
    return COUNT_AT[i]

# ---------------------------------------------------------------- mosaic schedule
rnd = random.Random(7)
# centros das fotos bem perto das bordas (podem vazar um pouco para fora da tela)
REGIONS = [(.20, .30, .12, .24), (.70, .80, .14, .28), (.20, .30, .44, .56), (.70, .80, .42, .58),
           (.20, .30, .74, .86), (.70, .80, .72, .86)]
SLOTS = [(.06, .05), (.48, .08), (.08, .38), (.44, .36), (.10, .62), (.46, .60), (.26, .20), (.28, .50)]

def schedule():
    items, nxt, k, last_slot = [], 0, 0, None
    order = [o for o in ORDER if o != 'EYE']
    for i, t in enumerate(TICKS[1:-1], 1):
        if EYE_T and EYE_T - 0.05 <= t < EYE_T + EYE_PAUSE:
            continue
        if t < nxt or k >= len(order):
            continue
        n = order[k]; k += 1
        u = (t - T_CD_START) / (T_CD_END - T_CD_START)
        isvid = n in VIDS
        feat = n in FEATURED
        hold = HOLD_FEAT if feat else HOLD_VID if isvid else HOLD_A + HOLD_B * u ** 1.3
        if t >= 15.4:   # no rufar: entram mais seguidas, mas cada uma fica na tela por ~4 entradas
            hold = .7 if feat else .3
        if n in STACK:
            hold = .3
        hold = LONG.get(n, hold)
        nxt = t + hold
        slot = rnd.choice([s for s in range(6) if s != last_slot]); last_slot = slot
        wfrac = .56 if n in CASCADE else .84 if feat or n in STACK else .56 if isvid else rnd.uniform(.46, .58)
        items.append(dict(n=n, t=t, slot=slot, wfrac=wfrac, vid=isvid, feat=feat))
    return items, order[k:]

HOLD_FEAT, HOLD_VID, HOLD_A, HOLD_B = .34, .36, .15, .03
ITEMS, LEFT = schedule()
print(f'ticks={NT} itens={len(ITEMS)} sobraram={LEFT}')

# preparar tiles
def shadowed_alpha(im):
    pad = 30
    sh = Image.new('RGBA', (im.width + 2*pad, im.height + 2*pad), (0, 0, 0, 0))
    m = Image.new('L', sh.size, 0); m.paste(im.split()[3].point(lambda v: int(v * .47)), (pad, pad + 10))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(18)))
    return sh, pad

def shadowed(im):
    pad = 30
    sh = Image.new('RGBA', (im.width + 2*pad, im.height + 2*pad), (0, 0, 0, 0))
    m = Image.new('L', sh.size, 0)
    ImageDraw.Draw(m).rectangle([pad, pad + 10, pad + im.width, pad + im.height + 10], fill=120)
    m = m.filter(ImageFilter.GaussianBlur(18))
    sh.putalpha(m)
    return sh, pad

for it in ITEMS:
    tw = int(W * it['wfrac'])
    if it['vid']:
        start, crop = VIDS[it['n']]
        it['frames'] = load_vid_frames(it['n'], start, crop, 4, tw)
        im0 = it['frames'][0]
    else:
        im0 = load_img(it['n'])
        th = int(tw * im0.height / im0.width)
        lim = .40 if it['n'] in CASCADE else .62 if it['feat'] or it['n'] in STACK else .42
        if th > H * lim:
            th = int(H * lim); tw = int(th * im0.width / im0.height)
        im0 = im0.resize((tw, th), Image.LANCZOS)
        it['img'] = im0
    it['size'] = im0.size
    reg = REGIONS[it['slot'] % len(REGIONS)]
    x = int(rnd.uniform(reg[0], reg[1]) * W - im0.width / 2)
    y = int(rnd.uniform(reg[2], reg[3]) * H - im0.height / 2)
    # perto das bordas, mas a foto aparece inteira (no máximo 15 px para fora)
    x = max(-15, min(W - im0.width + 15, x)); y = max(20, min(H - im0.height - 20, y))
    if it['feat']:   # centralizada, acima do contador
        x = (W - im0.width) // 2; y = int(H * .06)
    if it['n'] in STACK:
        x = (W - im0.width) // 2; y = int(H * STACK[it['n']])
    if it['n'] in COVER:
        base = next(o for o in ITEMS if o['n'] == COVER[it['n']][0])
        x = min(W - im0.width, base['pos'][0] + int(W * COVER[it['n']][1]))
        y = min(H - im0.height - 20, base['pos'][1] + int(H * COVER[it['n']][2]))
    if it['n'] in CASCADE:
        x, y = int(W * CASCADE[it['n']][0]), int(H * CASCADE[it['n']][1])
    it['pos'] = (x, y)
    it['shadow'] = shadowed(im0) if im0.mode != 'RGBA' else shadowed_alpha(im0)

MAXVIS = 4
_st = [o['t'] for o in ITEMS if o['n'] in STACK]
_stack2 = _st[1] if len(_st) > 1 else None
for i, it in enumerate(ITEMS):
    it['until'] = ITEMS[i + MAXVIS]['t'] if i + MAXVIS < len(ITEMS) else T_CD_END
    if EYE_T and it['t'] < EYE_T:
        it['until'] = min(it['until'], EYE_T)
    if it['feat']:   # fica enquanto as próximas entram por cima
        it['until'] = ITEMS[i + 5]['t'] if i + 5 < len(ITEMS) else T_HOLD_END - .25
    else:            # e a destacada limpa a tela
        nf_ = [o['t'] for o in ITEMS[i + 1:] if o['feat']]
        if nf_:
            it['until'] = min(it['until'], nf_[0])
    if it['n'] in STACK:   # as três horizontais ficam até a cena final
        it['until'] = T_HOLD_END - .25
    elif _stack2 is not None:   # quando a 2ª horizontal entra, só ficam as horizontais
        it['until'] = min(it['until'], _stack2)

EYE_FRAMES = []

# ---------------------------------------------------------------- fundo e textos
bg = ImageOps.exif_transpose(Image.open(path(25))).convert('RGB')
bg = ImageOps.fit(bg, (W, H), Image.LANCZOS, centering=(.5, .4))
bg = ImageEnhance.Color(bg).enhance(1.0)
bg = ImageEnhance.Brightness(bg).enhance(.62)
r, g, b = bg.split()
bg = Image.merge('RGB', (r.point(lambda v: min(255, v * 1.08 + 3)), g.point(lambda v: v * 1.0), b.point(lambda v: v * .86)))  # tom quente

def bg_at(t):
    z = 1 + 0.07 * min(t / T_HOLD_END, 1)
    cw, ch = int(W / z), int(H / z)
    x0, y0 = (W - cw) // 2, int((H - ch) * .4)
    return bg.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)

def text_layer(lines, font, spacing, cy, shadow=True):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    heights = [font.getbbox(l)[3] - font.getbbox(l)[1] for l, font in lines]
    total = sum(heights) + spacing * (len(lines) - 1)
    y = cy - total / 2
    for (l, fnt), h in zip(lines, heights):
        bb = fnt.getbbox(l)
        x = (W - (bb[2] - bb[0])) / 2 - bb[0]
        d.text((x, y - bb[1]), l, font=fnt, fill=(255, 255, 255, 255))
        y += h + spacing
    if shadow:
        a = lay.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .55))
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(a)
        sh.alpha_composite(lay); lay = sh
    return lay

F_ART = ImageFont.truetype(FSERIF, 190)
F_ART_I = ImageFont.truetype(FITAL, 190)
TITLE = text_layer([('Essa é', F_ART), ('minha arte.', F_ART_I)], None, 30, H * .45)
F_NUM = ImageFont.truetype(FSERIF, 380)
F_DIAS = ImageFont.truetype(FITAL, 96)
_num_cache = {}
def num_layer(v):
    if v not in _num_cache:
        s = f'{v:,}'.replace(',', '.')
        _num_cache[v] = text_layer([(s, F_NUM), ('dias', F_DIAS)], None, 34, H * .46)
    return _num_cache[v]

F_PHRASE = ImageFont.truetype(FSERIF, 92)
F_FINAL = ImageFont.truetype(FSERIF, 128)
CAP_Y = H * .84   # legenda no pé da tela
GRAD = Image.new('RGBA', (W, H), (0, 0, 0, 0))
_ga = np.zeros((H, W), np.uint8)
for yy in range(int(H * .42)):
    _ga[H - 1 - yy, :] = int(200 * (1 - yy / (H * .42)) ** 1.2)   # escurece embaixo
GRAD.putalpha(Image.fromarray(_ga))
# frase entra linha a linha enquanto ela opera
PH_LINES = [f'{FINAL_DAYS} dias para continuar', 'vestindo a minha', 'roupa mais cara...']
PH_AT = [0.25, 1.1, 1.95]
_full = text_layer([(l, F_PHRASE) for l in PH_LINES], None, 22, CAP_Y)
_hs = [F_PHRASE.getbbox(l)[3] - F_PHRASE.getbbox(l)[1] for l in PH_LINES]
_y0 = CAP_Y - (sum(_hs) + 22 * 2) / 2
LINE_LAYERS = []
for i in range(3):   # cada linha recortada do mesmo layout, para não pular de posição
    top = _y0 + sum(_hs[:i]) + 22 * i - 11; bot = top + _hs[i] + 22
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle([0, top - 6, W, bot + 6], fill=255)
    l = Image.new('RGBA', (W, H), (0, 0, 0, 0)); l.paste(_full, (0, 0), m); LINE_LAYERS.append(l)
FINAL_AT = OP_DUR - 1.3   # "Mas agora, como cirurgiã." ainda no fim da cirurgia
FINAL = text_layer([('Mas agora,', F_FINAL), ('como cirurgiã.', F_FINAL)], None, 16, CAP_Y)
def fade(lay, a):
    l = lay.copy(); l.putalpha(l.split()[3].point(lambda v: int(v * a))); return l

# ---------------------------------------------------------------- clipes em tela cheia
def full_frames(src, vf, dur):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', src, '-t', str(dur), '-vf', vf + f',scale={W}:{H},fps=30',
                                   '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    arr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return arr

# 68 em quadro inteiro; desfoca só a gaze/incisão embaixo (576x1024)
op_src = os.path.join(TMP, 'op68.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(OP_START), '-t', str(OP_DUR + .2), '-i', path(68),
                '-filter_complex', '[0:v]split[a][b];[b]crop=290:130:286:780,boxblur=18:2[g];[a][g]overlay=286:780,'
                'scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,' + WARM,
                '-an', '-c:v', 'libx264', '-crf', '12', op_src], check=True)
OP = full_frames(op_src, 'null', OP_DUR)
TOUCA = full_frames(path(65), WARM, TOUCA_DUR)

# ---------------------------------------------------------------- render
def comp(dst, lay, x, y):
    """alpha_composite que aceita posição negativa (foto vazando da tela)."""
    cx, cy = max(0, -x), max(0, -y)
    if cx >= lay.width or cy >= lay.height:
        return
    dst.alpha_composite(lay.crop((cx, cy, lay.width, lay.height)) if cx or cy else lay, (x + cx, y + cy))

def frame(t):
    if t < T_HOLD_END:
        im = bg_at(t).convert('RGBA')
        if t < T_TITLE_END and SHOW_TITLE:
            im.alpha_composite(TITLE)
            return im
        if EYE_T and EYE_T <= t < EYE_T + EYE_PAUSE:
            k = min(int((t - EYE_T) * FPS * .6), len(EYE_FRAMES) - 1)
            e = EYE_FRAMES[k]
            sh, pad = shadowed(e) if not hasattr(frame, 'eye_sh') else frame.eye_sh
            frame.eye_sh = (sh, pad)
            x, y = (W - e.width) // 2, int(H * .11)
            im.alpha_composite(sh, (x - pad, y - pad)); im.paste(e, (x, y))
        else:
            for it in ITEMS:
                if it['t'] <= t < it['until']:
                    x, y = it['pos']; sh, pad = it['shadow']
                    comp(im, sh, x - pad, y - pad)
                    if it['vid']:
                        fr = it['frames']; k = int((t - it['t']) * FPS * SPEED.get(it['n'], 1)) % len(fr)
                        im.paste(fr[k], (x, y))
                    else:
                        if it['img'].mode == 'RGBA': comp(im, it['img'], x, y)
                        else: im.paste(it['img'], (x, y))
        im.alpha_composite(num_layer(counter_value(t)))
        return im
    if t < T_OP_END:
        k = min(int((t - T_HOLD_END) * FPS), len(OP) - 1)
        im = Image.fromarray(OP[k]).convert('RGBA')
        lt = t - T_HOLD_END
        if lt < 0.3:   # 75 dissolve para a cirurgia
            prev = frame(T_HOLD_END - 1e-3).convert('RGB')
            im = Image.blend(prev, im.convert('RGB'), lt / 0.3).convert('RGBA')
        im.alpha_composite(GRAD)
        out = min(1, max(0, (lt - FINAL_AT) / 0.35))
        for i, at in enumerate(PH_AT):
            a = min(1, max(0, (lt - at) / 0.4)) * (1 - out)
            if a > 0:
                im.alpha_composite(fade(LINE_LAYERS[i], a))
        if out > 0:
            im.alpha_composite(fade(FINAL, out))
        return im
    k = min(int((t - T_OP_END) * FPS), len(TOUCA) - 1)
    im = Image.fromarray(TOUCA[k]).convert('RGBA')
    im.alpha_composite(GRAD); im.alpha_composite(FINAL)
    return im

# ---------------------------------------------------------------- áudio
def synth_audio():
    n = int(T_END * SR) + SR
    out = np.zeros(n)
    rng = np.random.default_rng(3)
    def add(sig, t, gain=1.0):
        i = int(t * SR); j = min(n, i + len(sig)); out[i:j] += sig[:j - i] * gain
    def tick(pitch):
        L = int(.05 * SR); tt = np.arange(L) / SR
        click = rng.standard_normal(L) * np.exp(-tt / .0025)
        click = np.diff(np.concatenate([[0], click]))
        tone = np.sin(2 * np.pi * pitch * tt) * np.exp(-tt / .012)
        body = np.sin(2 * np.pi * 820 * tt) * np.exp(-tt / .02) * .5
        return .5 * click + .45 * tone + body
    for i, t in enumerate(TICKS):
        u = (t - T_CD_START) / (T_CD_END - T_CD_START)
        add(tick(2600 if i % 2 else 2350), t, .55 + .25 * u + rng.uniform(-.05, .05))
    # base: acorde suave (Am9) até o 75, depois acorde aberto (Fmaj7 -> C) no final
    def pad(freqs, t0, t1, gain, att=.8, rel=1.0):
        L = int((t1 - t0 + rel) * SR); tt = np.arange(L) / SR
        env = np.minimum(1, tt / att) * np.where(tt > (t1 - t0), np.exp(-(tt - (t1 - t0)) / (rel / 3)), 1)
        s = sum(np.sin(2 * np.pi * f * tt + k) * (1 / (1 + k * .6)) for k, f in enumerate(freqs))
        s *= (1 + .15 * np.sin(2 * np.pi * .3 * tt))
        add(s * env / len(freqs), t0, gain)
    pad([110, 164.8, 220, 261.6, 329.6, 493.9], 0.0, T_CD_END, .32, att=1.2, rel=.4)
    # impacto grave no 75
    L = int(1.4 * SR); tt = np.arange(L) / SR
    add(np.sin(2 * np.pi * (48 + 30 * np.exp(-tt / .08)) * tt) * np.exp(-tt / .45), T_CD_END, .9)
    pad([87.3, 130.8, 174.6, 220, 261.6, 329.6], T_HOLD_END - .2, T_OP_END, .30, att=.6, rel=.6)
    pad([65.4, 130.8, 196, 261.6, 329.6, 392, 523.3], T_OP_END - .1, T_END, .34, att=.5, rel=.8)
    # fade out
    fe = int(T_END * SR); fl = int(.8 * SR)
    out[fe - fl:fe] *= np.linspace(1, 0, fl); out[fe:] = 0
    out = out[:fe]
    out = np.tanh(out * 1.2) / np.tanh(1.2) * .8
    out /= max(1e-9, np.abs(out).max()) / .89
    st = (np.stack([out, out], 1) * 32767).astype(np.int16)
    wpath = os.path.join(TMP, 'audio.wav')
    with wave.open(wpath, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
    return wpath

wav = synth_audio()
nf = int(T_END * FPS)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                      '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
                      '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
for fi in range(nf):
    p.stdin.write(frame(fi / FPS).convert('RGB').tobytes())
p.stdin.close(); p.wait()
print('ok', OUT, f'{T_END:.1f}s')

# versão sem som, para pôr "FRAGMENTS – Airmow" direto no Instagram
mute = OUT.replace('.mp4', '_sem_musica.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT, '-an', '-c:v', 'copy', '-movflags', '+faststart', mute], check=True)
print('ok', mute)
