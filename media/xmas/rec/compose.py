import json, math, random, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

W, H, FPS = 1080, 1920, 30
D = '/home/user/st/'
G = '/home/user/ig/'
TOTAL = 36.2
N = int(TOTAL * FPS)
F = lambda n, s: ImageFont.truetype(G + n, int(s))
GOLD = (255, 205, 90); RED = (255, 51, 38); WH = (255, 255, 255); SOFT = (235, 230, 225)
DSF = 1.5
CUR = json.load(open(D + 'cur.json'))

# ---------- backgrounds ----------
bg = Image.open(G + 'bg.png').convert('RGB')
w, h = bg.size; nw = int(h * W / H)
bgv = bg.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h)).resize((W, H), Image.LANCZOS)
BG_BIG = bgv.resize((int(W * 1.18), int(H * 1.18)), Image.LANCZOS)
d = bgv.filter(ImageFilter.GaussianBlur(30))
BG_DARK = Image.fromarray((np.asarray(d, np.float32) * 0.30).astype('uint8'))

# ---------- text sprites ----------
def sprite(txt, font, fill, maxw=1000, shadow=True):
    f = font
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    while tmp.textlength(txt, font=f) > maxw and f.size > 30:
        f = ImageFont.truetype(f.path, f.size - 4)
    l, t, r, b = tmp.textbbox((0, 0), txt, font=f)
    pad = 30
    im = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - l, pad - t + 4), txt, font=f, fill=(0, 0, 0, 200))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(8)))
        dr = ImageDraw.Draw(im)
    dr.text((pad - l, pad - t), txt, font=f, fill=fill + (255,))
    return im

def pill(txt, size=50):
    f = F('bs800.ttf', size)
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    tw = tmp.textlength(txt, font=f)
    im = Image.new('RGBA', (int(tw + 90), int(size * 1.5)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=im.height // 2, fill=RED + (255,))
    dr.text((im.width / 2, im.height / 2), txt, font=f, fill=WH + (255,), anchor='mm')
    return im

def put(frame, spr, cx, cy, t, t0, dur_in=0.35, rise=40, t_out=None):
    """composite sprite centered at (cx,cy) with fade/slide-in starting at t0"""
    if t < t0: return
    u = min(1, (t - t0) / dur_in)
    e = 1 - (1 - u) ** 3
    a = e
    if t_out is not None and t > t_out:
        a *= max(0, 1 - (t - t_out) / 0.2)
    if a <= 0: return
    s = spr
    if a < 1:
        s = spr.copy(); al = s.getchannel('A').point(lambda v: int(v * a)); s.putalpha(al)
    x = int(cx - s.width / 2); y = int(cy - s.height / 2 + (1 - e) * rise)
    frame.alpha_composite(s, (x, y))

# ---------- snow ----------
rnd = random.Random(3)
FL = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(40, 150), rnd.choice([2, 3, 3, 4, 5, 7]), rnd.uniform(0, 6)) for _ in range(220)]
def snow(frame, t, alpha=200):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    for x0, y0, sp, sz, ph in FL:
        y = (y0 + t * sp) % (H + 40) - 20; x = x0 + math.sin(t * 1.2 + ph) * 22
        dr.ellipse([x - sz, y - sz, x + sz, y + sz], fill=(255, 255, 255, alpha if sz > 3 else alpha // 2))
    frame.alpha_composite(lay)

# ---------- sources ----------
def uiframe(r):  # r = recording seconds
    i = max(0, min(len(CUR) - 1, int(round(r * FPS))))
    return Image.open(D + 'ui/%04d.jpg' % (i + 1)), i
def clipframe(name, s):
    fr = sorted(os.listdir(D + name))
    i = max(0, min(len(fr) - 1, int(s * FPS)))
    return Image.open(D + name + '/' + fr[i])

def panel(frame, img, y, border=True):
    if border:
        dr = ImageDraw.Draw(frame)
        dr.rectangle([(W - img.width) // 2 - 4, y - 4, (W + img.width) // 2 + 3, y + img.height + 3], outline=GOLD, width=4)
    frame.paste(img, ((W - img.width) // 2, y))

def punch(t, t0):  # zoom punch at cut
    u = (t - t0) / 0.25
    return 1 + 0.07 * max(0, 1 - u) ** 2

# smoothed camera for UI scenes (viewport coords)
cam = []
cx, cy = 820.0, 470.0
for i, (x, y) in enumerate(CUR):
    tx = x * 0.6 + 830 * 0.4
    ty = 455 + (y - 455) * (0.5 if y < 200 else 0.12)
    cx += (tx - cx) * 0.09; cy += (ty - cy) * 0.09
    cam.append((cx, cy))

# ---------- sprites ----------
S = {}
S['k_xmas'] = sprite('ESTA NAVIDAD', F('bs800.ttf', 160), WH)
S['k_fiesta'] = sprite('tus pantallas LED se visten de fiesta', F('Inter-SemiBold.otf', 46), GOLD)
S['llega'] = sprite('LLEGA', F('Inter-Bold.otf', 40), GOLD)
S['hvpfx'] = sprite('HV PIXEL FX 1.4', F('bs800.ttf', 150), WH)
S['nav'] = sprite('NAVIDAD Y AÑO NUEVO', F('bs800.ttf', 110), GOLD)
S['disp'] = pill('YA DISPONIBLE', 46)
S['pack'] = sprite('PACK NAVIDEÑO', F('Inter-Bold.otf', 34), GOLD)
for k, v in [('nieve', 'NIEVE'), ('foq', 'SERIE DE FOQUITOS'), ('esf', 'ESFERAS'), ('bas', 'BASTÓN DE CARAMELO')]:
    S[k] = sprite(v, F('bs800.ttf', 120), WH)
S['tempo_k'] = sprite('TAP AL RITMO', F('Inter-Bold.otf', 34), GOLD)
S['tempo'] = sprite('AL TEMPO DE TU MÚSICA', F('bs800.ttf', 110), WH)
S['cap_ui'] = sprite('Un clic y el efecto sale en vivo a tus pantallas', F('Inter-SemiBold.otf', 38), SOFT)
S['an_k'] = sprite('AÑO NUEVO', F('Inter-Bold.otf', 34), GOLD)
S['cuenta'] = sprite('CUENTA REGRESIVA', F('bs800.ttf', 120), GOLD)
S['cap_cuenta'] = sprite('Número a número, en todo tu pixel map', F('Inter-SemiBold.otf', 40), SOFT)
S['fuegos'] = sprite('FUEGOS ARTIFICIALES', F('bs800.ttf', 120), GOLD)
S['cap_fuegos'] = sprite('Que llenan toda tu pantalla', F('Inter-SemiBold.otf', 40), SOFT)
S['clic_k'] = sprite('UN SOLO CLIC', F('Inter-Bold.otf', 34), GOLD)
S['pal'] = sprite('PALETAS DE TEMPORADA', F('bs800.ttf', 112), WH)
for k, v in [('p_oro', 'Navidad oro'), ('p_an', 'Año Nuevo'), ('p_inv', 'Invierno')]:
    S[k] = sprite(v, F('Inter-Bold.otf', 52), GOLD)
S['ed_k'] = sprite('EDICIÓN DE TEMPORADA', F('Inter-Bold.otf', 34), GOLD)
S['disp1'] = sprite('DISPONIBLE HASTA', F('bs800.ttf', 120), WH)
S['disp2'] = sprite('EL 1 DE ENERO', F('bs800.ttf', 150), GOLD)
S['act'] = pill('ACTUALIZA HOY', 52)
S['e_k'] = sprite('ACTUALIZA HOY', F('Inter-Bold.otf', 44), GOLD)
S['e_t'] = sprite('HV PIXEL FX', F('bs800.ttf', 210), WH)
S['e_s'] = sprite('Edición Navidad y Año Nuevo', F('Inter-SemiBold.otf', 48), SOFT)
# whatsapp box
bx = Image.new('RGBA', (860, 190), (0, 0, 0, 0)); dr = ImageDraw.Draw(bx)
dr.rounded_rectangle([0, 0, 859, 189], radius=30, fill=(18, 18, 22, 235), outline=GOLD + (255,), width=3)
dr.text((430, 52), 'LICENCIAS POR WHATSAPP', font=F('Inter-Bold.otf', 32), fill=GOLD + (255,), anchor='mm')
dr.text((430, 128), '312 132 42 92', font=F('bs800.ttf', 100), fill=WH + (255,), anchor='mm')
S['wa'] = bx
S['e_d'] = sprite('Disponible hasta el 1 de enero', F('Inter-SemiBold.otf', 38), SOFT)

# scene boundaries (output seconds)
A, B, C, Dd, E, Fp, Gg, Hh = 0, 3.85, 9.2, 15.6, 21.9, 24.4, 28.2, 31.6
REC_OFF_B = B          # rec time = t - 3.85 for B and C
REC_OFF_F = Fp - 11.75  # rec 11.75 at out 24.4

def ui_crop(t, rec, side):
    img, i = uiframe(rec)
    vx, vy = cam[i]
    sw = side  # source square side (src px)
    x = vx * DSF - sw / 2; y = vy * DSF - sw / 2
    x = max(0, min(img.width - sw, x)); y = max(0, min(img.height - sw, y))
    return img.crop((int(x), int(y), int(x + sw), int(y + sw)))

def big_clip(name, s, t, t0, dur, region, out_w, out_h, zoom=True):
    im = clipframe(name, s)
    x0, y0, x1, y1 = region
    z = (1 + 0.08 * (t - t0) / dur) * punch(t, t0) if zoom else 1.0
    cw = (x1 - x0) / z; ch = (y1 - y0) / z
    cxr = (x0 + x1) / 2; cyr = (y0 + y1) / 2
    return im.crop((int(cxr - cw / 2), int(cyr - ch / 2), int(cxr + cw / 2), int(cyr + ch / 2))).resize((out_w, out_h), Image.LANCZOS)

def make(fi):
    t = fi / FPS
    if t < B:
        z = 1.0 + 0.12 * t / B
        bw, bh = int(W * z), int(H * z)
        im = BG_BIG.resize((bw, bh), Image.BILINEAR)
        fr = im.crop(((bw - W) // 2, (bh - H) // 2 - int(60 * t / B), (bw - W) // 2 + W, (bh - H) // 2 + H - int(60 * t / B))).convert('RGBA')
        grad = Image.linear_gradient('L').resize((W, H)).point(lambda v: int(max(0, (v - 110)) * 1.7))
        fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 255)), (0, 0)) if False else None
        black = Image.new('RGBA', (W, H), (0, 0, 0, 0)); black.putalpha(grad); fr.alpha_composite(black)
        snow(fr, t, 170)
        put(fr, S['k_xmas'], W / 2, 1360, t, 0.25)
        put(fr, S['k_fiesta'], W / 2, 1480, t, 1.1)
        if t < 0.4:
            k = Image.new('RGBA', (W, H), (0, 0, 0, int(255 * (1 - t / 0.4)))); fr.alpha_composite(k)
        return fr
    fr = BG_DARK.copy().convert('RGBA')
    if t < C:  # B: wide UI + title
        snow(fr, t, 110)
        rec = t - REC_OFF_B
        img, i = uiframe(rec)
        pz = punch(t, B)
        pw = int(1040 * pz); ph = int(pw * 1350 / 2400)
        ui = img.resize((pw, ph), Image.LANCZOS)
        panel(fr, ui, 1020 - (ph - 585) // 2)
        put(fr, S['llega'], W / 2, 420, t, B + 0.05)
        put(fr, S['hvpfx'], W / 2, 545, t, B + 0.2)
        put(fr, S['nav'], W / 2, 690, t, B + 3.0)
        put(fr, S['disp'], W / 2, 830, t, B + 3.6)
        return fr
    if t < Dd:  # C: zoomed UI following cursor
        rec = t - REC_OFF_B
        side = int(980 / punch(t, C))
        ui = ui_crop(t, rec, side).resize((1000, 1000), Image.LANCZOS)
        panel(fr, ui, 520)
        labels = [(C, 'nieve'), (5.3 + B, 'foq'), (6.5 + B, 'esf'), (7.7 + B, 'bas')]
        # label changes follow clicks: Nieve click rec5.3 -> out 9.15
        seq = [(9.15, 'nieve'), (10.35, 'foq'), (11.55, 'esf'), (12.75, 'bas'), (13.5, 'tempo')]
        cur = None
        for st, k in seq:
            if t >= st: cur = (st, k)
        if cur:
            if cur[1] == 'tempo':
                put(fr, S['tempo_k'], W / 2, 300, t, cur[0])
                put(fr, S['tempo'], W / 2, 405, t, cur[0])
            else:
                put(fr, S['pack'], W / 2, 300, t, 9.15)
                put(fr, S[cur[1]], W / 2, 405, t, cur[0], dur_in=0.2, rise=25)
        put(fr, S['cap_ui'], W / 2, 1585, t, 9.4)
        return fr
    if t < E:  # D countdown
        snow(fr, t, 60)
        src = clipframe('cd', t - Dd)
        cen = src.crop((690, 25, 1478, 485)).resize((1000, 584), Image.LANCZOS)
        sc = punch(t, Dd)
        if sc > 1: cen = cen.resize((int(1000 * sc), int(584 * sc)), Image.LANCZOS)
        panel(fr, cen, 540 - (cen.height - 584) // 2)
        full = src.resize((1000, int(1000 * src.height / src.width)), Image.LANCZOS)
        panel(fr, full, 1185)
        put(fr, S['an_k'], W / 2, 300, t, Dd)
        put(fr, S['cuenta'], W / 2, 405, t, Dd + 0.05)
        put(fr, S['cap_cuenta'], W / 2, 1540, t, Dd + 0.5)
        return fr
    if t < Fp:  # E fireworks
        src = clipframe('fw', t - E + 0.3)
        sc = 640 / src.height; big = src.resize((int(src.width * sc), 640), Image.LANCZOS)
        u = (t - E) / (Fp - E); x = int((big.width - 1000) * (0.5 - 0.5 * math.cos(math.pi * u)))
        im = big.crop((x, 0, x + 1000, 640))
        a = np.asarray(im, np.float32); gl = np.asarray(im.filter(ImageFilter.GaussianBlur(10)), np.float32)
        im = Image.fromarray(np.clip(a * 1.6 + gl * 1.4, 0, 255).astype('uint8'))
        snow(fr, t, 50)
        panel(fr, im, 690)
        put(fr, S['an_k'], W / 2, 300, t, E)
        put(fr, S['fuegos'], W / 2, 405, t, E + 0.05)
        put(fr, S['cap_fuegos'], W / 2, 1450, t, E + 0.4)
        return fr
    if t < Gg:  # F palettes (UI)
        rec = t - REC_OFF_F
        side = int(980 / punch(t, Fp))
        ui = ui_crop(t, rec, side).resize((1000, 1000), Image.LANCZOS)
        panel(fr, ui, 520)
        put(fr, S['clic_k'], W / 2, 300, t, Fp)
        put(fr, S['pal'], W / 2, 405, t, Fp + 0.05)
        seq = [(12.7 + REC_OFF_F, 'p_oro'), (13.9 + REC_OFF_F, 'p_an'), (15.0 + REC_OFF_F, 'p_inv')]
        for j, (st, k) in enumerate(seq):
            nxt = seq[j + 1][0] if j + 1 < len(seq) else 99
            if st <= t < nxt:
                put(fr, S[k], W / 2, 1585, t, st, dur_in=0.2, rise=20)
        return fr
    if t < Hh:  # G available + texto LED
        snow(fr, t, 90)
        src = clipframe('tx', t - Gg)
        im = src.crop((690, 25, 1478, 485)).resize((1000, 584), Image.LANCZOS)
        sc = punch(t, Gg)
        if sc > 1: im = im.resize((int(1000 * sc), int(584 * sc)), Image.LANCZOS)
        panel(fr, im, 760 - (im.height - 584) // 2)
        put(fr, S['ed_k'], W / 2, 330, t, Gg)
        put(fr, S['disp1'], W / 2, 450, t, Gg + 0.05)
        put(fr, S['disp2'], W / 2, 610, t, Gg + 0.35)
        put(fr, S['act'], W / 2, 1460, t, 30.0)
        return fr
    # H end card
    snow(fr, t, 150)
    put(fr, S['e_k'], W / 2, 640, t, Hh)
    put(fr, S['e_t'], W / 2, 790, t, Hh + 0.1)
    put(fr, S['e_s'], W / 2, 950, t, Hh + 0.3)
    put(fr, S['wa'], W / 2, 1160, t, Hh + 0.5)
    put(fr, S['e_d'], W / 2, 1340, t, Hh + 0.7)
    if t > TOTAL - 0.5:
        k = Image.new('RGBA', (W, H), (0, 0, 0, int(255 * (t - (TOTAL - 0.5)) / 0.5))); fr.alpha_composite(k)
    return fr

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        for tt in map(float, sys.argv[2:]):
            make(int(tt * FPS)).convert('RGB').resize((360, 640)).save(D + 'chk_%05.2f.jpg' % tt, quality=85)
        sys.exit()
    a, b = int(sys.argv[1]), int(sys.argv[2])
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', D + f'part_{a:04d}.tmp.mp4'], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(make(fi).convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    if p.returncode == 0:
        os.replace(D + f'part_{a:04d}.tmp.mp4', D + f'part_{a:04d}.mp4')
    print('done', a, b, p.returncode)
