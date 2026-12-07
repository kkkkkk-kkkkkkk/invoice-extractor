# -*- coding: utf-8 -*-
"""r231: ClickD 三条竖版下载引导视频生成器（v2 分区版式）
1080x1920 @30fps -> PNG 序列 -> ffmpeg
"""
import os, math, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 30
DUR = 18.0
N = int(FPS * DUR)
OUT = r'E:\代码服务\deliverables\r231_clickd'

F_BOLD = r'C:\Windows\Fonts\segoeuib.ttf'
F_REG = r'C:\Windows\Fonts\segoeui.ttf'
if not os.path.exists(F_BOLD):
    F_BOLD = r'C:\Windows\Fonts\arialbd.ttf'
    F_REG = r'C:\Windows\Fonts\arial.ttf'

APPS = [
    dict(slug='clickd', name='ClickD',
         tag='Rides · Food · Deliveries · Local services',
         beats=[(2.3, 5.6, 'Need a ride, food,\ndeliveries or\nlocal services?'),
                (6.0, 9.6, 'ClickD brings it all\ntogether in one app!'),
                (10.4, 15.4, 'Open the App Store or Google Play Store, search for ClickD and download the app to get started.')],
         c1=(255, 122, 0), c2=(206, 32, 44), accent=(255, 214, 102)),
    dict(slug='clickd_go', name='ClickD Go',
         tag='For drivers & service providers',
         beats=[(2.3, 5.6, 'Be your own boss and\nearn money on your\nown schedule'),
                (6.0, 9.6, 'Rides, deliveries or\nother services'),
                (10.4, 15.4, 'Open the App Store or Google Play Store, search for ClickD Go and download the app to get started.')],
         c1=(0, 170, 152), c2=(0, 74, 112), accent=(122, 255, 214)),
    dict(slug='clickd_connect', name='ClickD Connect',
         tag='For business owners',
         beats=[(2.3, 5.6, 'Own a business?'),
                (6.0, 9.6, 'Reach more customers,\nreceive orders and\nmanage your business\nwith ease'),
                (10.4, 15.4, 'Open the App Store or Google Play Store, search for ClickD Connect and download the app to get started.')],
         c1=(96, 82, 232), c2=(26, 20, 78), accent=(168, 202, 255)),
]


def font(sz, bold=True):
    return ImageFont.truetype(F_BOLD if bold else F_REG, sz)


def wrap(draw, text, f, maxw):
    out = []
    for para in text.split('\n'):
        words, line = para.split(), ''
        for w in words:
            t = (line + ' ' + w).strip()
            if draw.textlength(t, font=f) <= maxw:
                line = t
            else:
                if line:
                    out.append(line)
                line = w
        if line:
            out.append(line)
    return out


def block(draw, text, f, cy, fill, alpha, maxw=880, cx=W // 2, lh=None):
    """在 cy 处垂直居中排一段文本"""
    if alpha <= 0.01:
        return
    lh = lh or int(f.size * 1.36)
    lines = wrap(draw, text, f, maxw)
    total = len(lines) * lh
    y = cy - total / 2 + lh * 0.1
    for ln in lines:
        w = draw.textlength(ln, font=f)
        draw.text((cx - w / 2, y), ln, font=f, fill=fill + (int(255 * alpha),))
        y += lh


def ease_out(t):
    return 1 - (1 - t) ** 3


def ramp(t, a, b):
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    return (t - a) / (b - a)


def make_frame(app, t):
    img = Image.new('RGB', (W, H), app['c2'])
    d = ImageDraw.Draw(img, 'RGBA')

    # 竖直渐变
    for y in range(0, H, 4):
        k = y / H
        c = tuple(int(app['c1'][i] * (1 - k) * 0.62 + app['c2'][i] * (0.38 + 0.62 * k)) for i in range(3))
        d.rectangle([0, y, W, y + 4], fill=c)

    # 漂移光斑
    for i, (ox, oy, r, sp) in enumerate([(0.32, 0.22, 560, 0.33), (0.74, 0.68, 660, 0.21), (0.5, 0.5, 820, 0.14)]):
        cx = W * ox + math.sin(t * sp + i * 1.7) * 100
        cy = H * oy + math.cos(t * sp * 0.8 + i * 1.7) * 120
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        dl.ellipse([cx - r, cy - r, cx + r, cy + r], fill=app['accent'] + (18,))
        img = Image.alpha_composite(img.convert('RGBA'), layer.filter(ImageFilter.GaussianBlur(100))).convert('RGB')
        d = ImageDraw.Draw(img, 'RGBA')

    # ===== 头部：图标 + 名称 + 副标（常驻，出场动画） =====
    a_logo = ramp(t, 0.25, 1.05)
    sz = 168
    icon_cy = 500
    icon_cy_v = icon_cy + (1 - ease_out(a_logo)) * 40
    x0 = W // 2 - sz // 2
    y0 = int(icon_cy_v - sz / 2)
    box = Image.new('RGBA', (sz, sz), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, sz - 1, sz - 1], radius=44, fill=(255, 255, 255, int(242 * a_logo)))
    img.paste(box, (x0, y0), box)
    fLg = font(96)
    letter = 'C'
    lw = d.textlength(letter, font=fLg)
    d.text((W // 2 - lw / 2, y0 + 30), letter, font=fLg, fill=app['c1'] + (int(255 * a_logo),))

    a_name = ramp(t, 0.85, 1.6)
    yn = y0 + sz + 40
    fN = font(84)
    nw = d.textlength(app['name'], font=fN)
    d.text((W // 2 - nw / 2, yn), app['name'], font=fN, fill=(255, 255, 255, int(255 * a_name)))

    a_tag = ramp(t, 1.2, 1.9)
    fT = font(36, False)
    yt = yn + 118
    tl = wrap(d, app['tag'], fT, W - 160)
    for i, ln in enumerate(tl):
        w = d.textlength(ln, font=fT)
        d.text((W // 2 - w / 2, yt + i * 50), ln, font=fT, fill=(255, 255, 255, int(205 * a_tag)))

    # ===== 正文三拍：居中层 =====
    BODY_CY = 1090
    for idx, (t0, t1, txt) in enumerate(app['beats']):
        a_in = ramp(t, t0, t0 + 0.6)
        a_out = 1 - ramp(t, t1 - 0.45, t1)
        a = min(a_in, a_out)
        if a <= 0.01:
            continue
        if idx == 2:
            f = font(46)
            lh = 74
            maxw = 860
        elif idx == 1:
            f = font(62)
            lh = 96
            maxw = 860
        else:
            f = font(70)
            lh = 100
            maxw = 880
        slide = (1 - ease_out(a_in)) * 36
        block(d, txt, f, BODY_CY + slide, (255, 255, 255), a, maxw=maxw, lh=lh)

    # ===== 店铺徽章 10.4 起淡入 =====
    a4 = ramp(t, 10.4, 11.2) * (1 - ramp(t, 15.2, 15.8))
    if a4 > 0:
        bw, bh, gap = 360, 96, 26
        total = bw * 2 + gap
        bx = W // 2 - total // 2
        by = 1500 + (1 - ease_out(a4)) * 30
        for i, label in enumerate(['App Store', 'Google Play']):
            x = bx + i * (bw + gap)
            d.rounded_rectangle([x, by, x + bw, by + bh], radius=24,
                                fill=(255, 255, 255, int(28 * a4)),
                                outline=(255, 255, 255, int(140 * a4)), width=2)
            fB = font(38)
            wl = d.textlength(label, font=fB)
            d.text((x + bw / 2 - wl / 2, by + 26), label, font=fB, fill=(255, 255, 255, int(245 * a4)))

    # ===== 结尾卡 15.7-18 =====
    a5 = ramp(t, 15.7, 16.5)
    if a5 > 0:
        d.rectangle([0, 0, W, H], fill=(0, 0, 0, int(96 * a5)))
        fE = font(86)
        lines = [('Download', fE, (255, 255, 255)), (app['name'], font(102), app['accent']),
                 ('free today', fE, (255, 255, 255))]
        yy = 760 - 36 * (1 - ease_out(a5))
        for txt, f, col in lines:
            w = d.textlength(txt, font=f)
            d.text((W // 2 - w / 2, yy), txt, font=f, fill=col + (int(255 * a5),))
            yy += int(f.size * 1.42)

    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for app in APPS:
        fdir = os.path.join(OUT, 'frames_' + app['slug'])
        os.makedirs(fdir, exist_ok=True)
        for i in range(N):
            make_frame(app, i / FPS).save(os.path.join(fdir, '%04d.png' % i), compress_level=1)
        print('done', app['slug'], N)
    json.dump([{k: v for k, v in a.items() if k != 'beats'} | {'beats': [[b[0], b[1], b[2]] for b in a['beats']]}
               for a in APPS],
              open(os.path.join(OUT, 'config.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
