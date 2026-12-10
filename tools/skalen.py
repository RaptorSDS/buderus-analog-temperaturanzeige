#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""
Erzeugt Ersatzskalen (60 x 35 mm) für analoge Drehspul-Voltmeter vom Typ 85C1.

1. Vermessung des Scans: Bogen (Kreisfit), Zeigerdrehpunkt, Winkel aller 0,1-V-Striche.
2. Saubere Neuzeichnung der Original-Volt-Skala.
3. Temperatur-Skalen (°C) aus Stützpunkten Temperatur -> Spannung
   (monotone kubische Interpolation, PCHIP), Spannung -> Zeigerwinkel (linearer Fit der Messung).

Abhängigkeiten: Python 3, numpy, Pillow.  Aufruf:  python3 tools/skalen.py
"""
import json, math, os, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_SKALEN = os.path.join(ROOT, 'skalen')
OUT_DATEN = os.path.join(ROOT, 'daten')
PLATE_W, PLATE_H = 60.0, 35.0           # Skalenblech in mm (= Außenkanten des Scans)
MIKRO = ('© RaptorSDS · github.com/RaptorSDS/buderus-analog-temperaturanzeige · CC BY-NC 4.0 · '
         'Verkauf und kommerzielle Nutzung verboten · ')
MIKRO_H = 0.45                          # Versalhöhe der Mikroschrift in mm


def font(names, size):
    cands = names + ['DejaVuSans.ttf', 'arial.ttf']
    dirs = ['', '/usr/share/fonts/truetype/liberation/', '/usr/share/fonts/truetype/dejavu/',
            'C:/Windows/Fonts/', '/Library/Fonts/', '/System/Library/Fonts/Supplemental/']
    for n in cands:
        for d in dirs:
            try:
                return ImageFont.truetype(d + n, size)
            except OSError:
                pass
    raise SystemExit('Keine TrueType-Schrift gefunden (Liberation Sans / DejaVu Sans / Arial).')

F_REG = ['LiberationSans-Regular.ttf', 'arial.ttf', 'Arial.ttf']
F_BOLD = ['DejaVuSans-Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf']

# ---------------------------------------------------------------- Instrumente
INSTRUMENTE = {
    'zhfu_85c1_0-3V': dict(
        scan='scans/zhfu_85c1_0-3V_scan.png', vmax=3.0,
        a_first=-44.4, a_last=43.1,                 # grobe Winkel der Endstriche (Start der Suche)
        fit_x=(200, 1200), fit_excl=(630, 780, 320), fit_ymax=430,
        textbloecke=[(155, 384, 533, 668), (1033, 1330, 548, 659)],
        bohrungen=[(337.97, 764.20), (1074.05, 756.79)],
        strich_px=dict(kurz=48, mittel=67, lang=91, breit_kurz=8, breit_lang=12, bogen=12),
    ),
    'heschen_85c1_0-5V': dict(
        scan='scans/heschen_85c1_0-5V_scan.png', vmax=5.0,
        a_first=-46.7, a_last=45.46,
        fit_x=(260, 1180), fit_excl=(640, 780, 330), fit_ymax=440,
        textbloecke=[(77, 420, 42, 96), (86, 559, 501, 583), (246, 392, 607, 663), (1083, 1339, 599, 655)],
        bohrungen=[(351.34, 766.63), (1082.57, 761.63)],
        strich_px=dict(kurz=59, mittel=78, lang=98, breit_kurz=9, breit_lang=13, bogen=13),
    ),
}

# Temperatur -> Spannung (Stützpunkte). Gilt für die Buderus-Fühlerwerte, siehe README.
KESSEL_WW = dict(T=[20, 30, 40, 50, 70, 90], U=[2.47, 2.28, 2.09, 1.83, 1.35, 0.96])
AUSSEN = dict(T=[-20, -10, 0, 10, 15, 20, 30], U=[4.55, 4.30, 3.97, 3.57, 3.35, 3.06, 2.43])

SKALEN = [
    dict(name='volt_0-3V', instr='zhfu_85c1_0-3V', typ='volt'),
    dict(name='volt_0-5V', instr='heschen_85c1_0-5V', typ='volt'),
    dict(name='grad_0-3V_brauchwasser', instr='zhfu_85c1_0-3V', typ='grad', kennlinie=KESSEL_WW,
         T=range(20, 91, 5), beschriftung=range(20, 91, 10), titel='Brauchwasser'),
    dict(name='grad_0-3V_kessel', instr='zhfu_85c1_0-3V', typ='grad', kennlinie=KESSEL_WW,
         T=range(20, 91, 5), beschriftung=range(20, 91, 10), titel='Kessel'),
    dict(name='grad_0-3V_vorlauf', instr='zhfu_85c1_0-3V', typ='grad', kennlinie=KESSEL_WW,
         T=range(20, 91, 5), beschriftung=range(20, 91, 10), titel='Vorlauf'),
    dict(name='grad_0-3V_ruecklauf', instr='zhfu_85c1_0-3V', typ='grad', kennlinie=KESSEL_WW,
         T=range(20, 91, 5), beschriftung=range(20, 91, 10), titel='Rücklauf'),
    dict(name='grad_0-5V_aussen', instr='heschen_85c1_0-5V', typ='grad', kennlinie=AUSSEN,
         T=range(-20, 31, 5), beschriftung=range(-20, 31, 10), titel='Außentemperatur', schmal=True),
]


# ---------------------------------------------------------------- Vermessung
def kreisfit(x, y):
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    c = np.linalg.lstsq(A, x ** 2 + y ** 2, rcond=None)[0]
    return c[0], c[1], math.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)


def vermessen(cfg):
    img = Image.open(os.path.join(ROOT, cfg['scan'])).convert('L')
    B = np.array(img) < 128
    W, H = img.size
    pts = []
    ex0, ex1, exy = cfg['fit_excl']
    for x in range(*cfg['fit_x']):                     # Innenkante des Bogens je Spalte
        lim = exy if ex0 < x < ex1 else cfg['fit_ymax']
        ys = np.where(B[140:lim, x])[0] + 140
        if len(ys):
            pts.append((x, ys.max()))
    pts = np.array(pts, float)
    for _ in range(4):
        cx, cy, r = kreisfit(pts[:, 0], pts[:, 1])
        d = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r
        pts = pts[np.abs(d) < 3]
    n = int(round(cfg['vmax'] * 10)) + 1
    ang = []
    for a in np.linspace(cfg['a_first'], cfg['a_last'], n):   # Schwerpunkt jedes Strichs
        th = np.radians(np.arange(a - 0.7, a + 0.7, 0.01))
        s = np.zeros(len(th))
        for R in np.arange(r + 14, r + 30):
            s += B[(cy - R * np.cos(th)).round().astype(int), (cx + R * np.sin(th)).round().astype(int)]
        ang.append(math.degrees((th * s).sum() / s.sum()))
    ang = np.array(ang)
    U = np.arange(n) / 10
    k, a0 = np.polyfit(U, ang, 1)
    sx, sy = W / PLATE_W, H / PLATE_H
    return dict(scan_px=[W, H], px_pro_mm=(sx + sy) / 2, px_pro_mm_xy=[sx, sy],
                drehpunkt_px=[cx, cy], radius_innen_px=r, winkel_gemessen=ang.tolist(),
                grad_pro_volt=k, winkel_0V=a0, winkel_max_abw=float(np.abs(ang - (k * U + a0)).max()),
                verdrehung=a0 + k * cfg['vmax'] / 2)


# ---------------------------------------------------------------- Kennlinie
def pchip(Tp, Up):
    Tp, Up = np.asarray(Tp, float), np.asarray(Up, float)
    n = len(Tp); h = np.diff(Tp); d = np.diff(Up) / h; m = np.zeros(n); m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(T):
        i = min(max(np.searchsorted(Tp, T, side='right') - 1, 0), n - 2); t = (T - Tp[i]) / h[i]
        return ((2 * t ** 3 - 3 * t ** 2 + 1) * Up[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
                + (-2 * t ** 3 + 3 * t ** 2) * Up[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])
    return f


# ---------------------------------------------------------------- Zeichnen
def zeichne(skala, cfg, mess, dpi):
    k = dpi / 25.4
    s = mess['px_pro_mm']; cx, cy = mess['drehpunkt_px']; r = mess['radius_innen_px']; rot = mess['verdrehung']
    vmax = cfg['vmax']; sp = cfg['strich_px']
    U2A = lambda u: mess['winkel_0V'] + mess['grad_pro_volt'] * u - rot   # gerade gerichtet
    P = (PLATE_W / 2, cy / s); Rin = r / s
    L_S, L_M, L_L = sp['kurz'] / s, sp['mittel'] / s, sp['lang'] / s
    W_S, W_L, ARC = sp['breit_kurz'] / s, sp['breit_lang'] / s, sp['bogen'] / s

    def pt(a, R):
        a = math.radians(a); return (P[0] + R * math.sin(a), P[1] - R * math.cos(a))

    def scan2mm(x, y):
        dx, dy = x - cx, y - cy
        return pt(math.degrees(math.atan2(dx, -dy)) - rot, math.hypot(dx, dy) / s)

    W, H = round(PLATE_W * k), round(PLATE_H * k)
    img = Image.new('L', (W, H), 255); dr = ImageDraw.Draw(img)
    X = lambda p: (p[0] * k, p[1] * k)

    def strich(a, L, w, R0=Rin):
        da = math.degrees(w / 2 / (R0 + L / 2))
        dr.polygon([X(p) for p in [pt(a - da, R0), pt(a + da, R0), pt(a + da, R0 + L), pt(a - da, R0 + L)]], fill=0)

    def zahl(txt, a, fnt, squeeze=1.0, R=None):
        bb = fnt.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        t = Image.new('L', (tw + 20, th + 20), 0)
        ImageDraw.Draw(t).text((10 - bb[0], 10 - bb[1]), txt, font=fnt, fill=255)
        if squeeze != 1.0:
            t = t.resize((round(t.width * squeeze), t.height), Image.LANCZOS)
        t = t.rotate(-a, resample=Image.BICUBIC, expand=True)
        c = X(pt(a, R if R else Rin + L_L + 1.5))
        img.paste(0, (round(c[0] - t.width / 2), round(c[1] - t.height / 2)), t)

    # Bogen 0..Vmax und Endstriche
    aa = np.linspace(U2A(0), U2A(vmax), 800)
    dr.polygon([X(pt(a, Rin)) for a in aa] + [X(pt(a, Rin + ARC)) for a in aa[::-1]], fill=0)
    for a in (U2A(0), U2A(vmax)):
        strich(a, L_L * 0.8, W_L, Rin - 1.6)

    teilung = []
    if skala['typ'] == 'volt':
        fnt = font(F_REG, int(2.6 * k))
        for i in range(1, int(round(vmax * 10))):
            u = i / 10; a = U2A(u)
            if i % 10 == 0:
                strich(a, L_L, W_L); zahl(str(i // 10), a, fnt)
            elif i % 5 == 0:
                strich(a, L_M, W_L)
            else:
                strich(a, L_S, W_S)
        zahl('0', U2A(0), fnt, R=Rin + L_L + 0.6)
        zahl(f'{vmax:g}', U2A(vmax), fnt, R=Rin + L_L + 0.6)
        dr.text((PLATE_W / 2 * k, 17.0 * k), 'V', font=font(F_BOLD, int(8.5 * k)), fill=0, anchor='mm')
        y = 21.6; w = 5.0                                   # Gleichstromzeichen
        dr.rectangle([X((30 - w / 2, y)), X((30 + w / 2, y + 0.45))], fill=0)
        for j in range(3):
            x0 = 30 - w / 2 + j * (w / 3)
            dr.rectangle([X((x0 + 0.15, y + 1.0)), X((x0 + w / 3 - 0.15, y + 1.45))], fill=0)
    else:
        kl = skala['kennlinie']; f = pchip(kl['T'], kl['U'])
        fnt = font(F_REG, int((2.3 if skala.get('schmal') else 2.6) * k))
        for T in skala['T']:
            u = float(f(T)); a = U2A(u); major = T in skala['beschriftung']
            strich(a, L_L if major else L_S, W_L if major else W_S)
            if major:
                zahl(str(T), a, fnt, 0.7 if skala.get('schmal') else 1.0)
            teilung.append(dict(T=T, U=round(u, 4), winkel=round(a, 3), quelle='Vorgabe' if T in kl['T'] else 'interpoliert'))
        dr.text((PLATE_W / 2 * k, 17.5 * k), '°C', font=font(F_BOLD, int(8.5 * k)), fill=0, anchor='mm')
        ty = 23.8 if skala['instr'].startswith('zhfu') else 26.3
        dr.text((PLATE_W / 2 * k, ty * k), skala['titel'], font=font(F_REG, int(2.1 * k)), fill=0, anchor='mm')

    # Bohrungen als Fadenkreuz
    lw = max(1, round(0.1 * k))
    for hp in cfg['bohrungen']:
        c = X(scan2mm(*hp)); rr = 1.2 * k
        dr.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], outline=0, width=lw)
        dr.line([c[0] - rr * 1.5, c[1], c[0] + rr * 1.5, c[1]], fill=0, width=lw)
        dr.line([c[0], c[1] - rr * 1.5, c[0], c[1] + rr * 1.5], fill=0, width=lw)
    # Mikroschrift: innen entlang des Bogens und an der Oberkante
    fm = font(F_REG, max(6, round(MIKRO_H / 0.708 * k)))
    R_m = Rin - 0.55; a = U2A(0) + 2.0; a_end = U2A(vmax) - 2.0; i = 0
    while True:
        ch = MIKRO[i % len(MIKRO)]; w = fm.getlength(ch) / k
        da = math.degrees(w / R_m)
        if a + da > a_end:
            break
        if ch != ' ':
            bb = fm.getbbox(ch); t = Image.new('L', (bb[2] + 8, bb[3] + 8), 0)
            ImageDraw.Draw(t).text((4, 4), ch, font=fm, fill=255)
            t = t.rotate(-(a + da / 2), resample=Image.BICUBIC, expand=True)
            c = X(pt(a + da / 2, R_m))
            img.paste(0, (round(c[0] - t.width / 2), round(c[1] - t.height / 2)), t)
        a += da; i += 1
    zeile = MIKRO * 3
    while fm.getlength(zeile) / k > PLATE_W - 2:
        zeile = zeile[:-1]
    dr.text((PLATE_W / 2 * k, 0.75 * k), zeile, font=fm, fill=0, anchor='mm')
    # Beschriftungsblöcke aus dem Scan übernehmen (gerade gerichtet, geglättet)
    scg = Image.open(os.path.join(ROOT, cfg['scan'])).convert('L')
    for (x0, x1, y0, y1) in cfg['textbloecke']:
        mg = 10; f2 = k / s
        cr = scg.crop((x0 - mg, y0 - mg, x1 + mg + 1, y1 + mg + 1)).rotate(rot, resample=Image.BICUBIC, fillcolor=255)
        cr = cr.resize((round(cr.width * f2), round(cr.height * f2)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(f2 * 0.6))
        c = X(scan2mm((x0 + x1) / 2, (y0 + y1) / 2))
        img.paste(0, (round(c[0] - cr.width / 2), round(c[1] - cr.height / 2)), cr.point(lambda v: 255 if v < 128 else 0))
    return img, teilung


def mit_rahmen(img, dpi, M=6):
    k = dpi / 25.4
    cw, ch = round((PLATE_W + 2 * M) * k), round((PLATE_H + 2 * M) * k)
    cv = Image.new('L', (cw, ch), 255); cv.paste(img, (round(M * k), round(M * k))); d = ImageDraw.Draw(cv)
    lw = max(1, round(0.1 * k)); x0, y0, x1, y1 = M * k, M * k, (M + PLATE_W) * k, (M + PLATE_H) * k
    d.rectangle([x0 - lw, y0 - lw, x1 + lw - 1, y1 + lw - 1], outline=0, width=lw)   # Schnittlinie außen
    g, L = 0.8 * k, 4.5 * k
    for x in (x0, x1):
        for y in (y0, y1):
            sx = -1 if x == x0 else 1; sy = -1 if y == y0 else 1
            d.line([x, y + sy * g, x, y + sy * (g + L)], fill=0, width=lw)
            d.line([x + sx * g, y, x + sx * (g + L), y], fill=0, width=lw)
    xm, ym, mk = (x0 + x1) / 2, (y0 + y1) / 2, 3.5 * k
    d.line([xm, y0 - g, xm, y0 - g - mk], fill=0, width=lw); d.line([xm, y1 + g, xm, y1 + g + mk], fill=0, width=lw)
    d.line([x0 - g, ym, x0 - g - mk, ym], fill=0, width=lw); d.line([x1 + g, ym, x1 + g + mk, ym], fill=0, width=lw)
    return cv


def a4_pdf(blaetter, pfad, dpi=1200, titel=''):
    """Mehrere gerahmte Skalen untereinander auf A4, mit 50-mm-Kontrollmaß."""
    k = dpi / 25.4
    A4 = Image.new('L', (round(210 * k), round(297 * k)), 255); d = ImageDraw.Draw(A4)
    f3 = font(F_REG, int(3.5 * k)); lw = max(1, round(0.1 * k))
    d.text((105 * k, 15 * k), titel, font=f3, fill=0, anchor='mm')
    y = 22 * k
    for cv in blaetter:
        A4.paste(cv, (round((210 * k - cv.width) / 2), round(y))); y += cv.height + 2 * k
    y += 6 * k
    d.text((105 * k, y), 'Drucken in „Tatsächlicher Größe“ / 100 % – nicht „An Seite anpassen“', font=f3, fill=0, anchor='mm')
    bx, by = (105 - 25) * k, y + 10 * k
    d.rectangle([bx, by, bx + 50 * k, by + 0.3 * k], fill=0)
    for i in range(11):
        t = 1.5 * k if i % 5 == 0 else 0.8 * k
        d.line([bx + i * 5 * k, by - t, bx + i * 5 * k, by], fill=0, width=lw)
    d.text((105 * k, by + 4 * k), 'Kontrollmaß 50 mm', font=f3, fill=0, anchor='mm')
    A4.convert('1').save(pfad, resolution=dpi)


def main():
    os.makedirs(OUT_SKALEN, exist_ok=True); os.makedirs(OUT_DATEN, exist_ok=True)
    mess = {}
    for name, cfg in INSTRUMENTE.items():
        m = vermessen(cfg); mess[name] = m
        s = m['px_pro_mm']; cx, cy = m['drehpunkt_px']; r = m['radius_innen_px']
        with open(os.path.join(OUT_DATEN, f'bogenwerte_{name}.csv'), 'w', newline='') as fh:
            w = csv.writer(fh, delimiter=';')
            w.writerow(['U_V', 'winkel_gemessen_grad', 'winkel_linear_gerade_grad', 'x_px', 'y_px', 'bogenabstand_px', 'bogenabstand_mm'])
            ang = m['winkel_gemessen']
            for i, a in enumerate(ang):
                u = i / 10; ar = math.radians(a)
                bl = '' if i == 0 else math.radians(a - ang[i - 1]) * r
                w.writerow([f'{u:.1f}', f'{a:.3f}', f"{m['winkel_0V'] + m['grad_pro_volt'] * u - m['verdrehung']:.3f}",
                            f'{cx + r * math.sin(ar):.1f}', f'{cy - r * math.cos(ar):.1f}',
                            '' if bl == '' else f'{bl:.1f}', '' if bl == '' else f'{bl / s:.3f}'])
        geo = dict(m, drehpunkt_mm_von_links=cx / s, drehpunkt_mm_von_oben=cy / s,
                   drehpunkt_mm_unter_unterkante=cy / s - PLATE_H, radius_innen_mm=r / s,
                   strichlaengen_mm={kk: v / s for kk, v in cfg['strich_px'].items()})
        with open(os.path.join(OUT_DATEN, f'geometrie_{name}.json'), 'w') as fh:
            json.dump(geo, fh, indent=2, ensure_ascii=False)
        print(f"{name}: Drehpunkt {cx:.1f}/{cy:.1f} px, r={r:.1f} px ({r / s:.2f} mm), "
              f"{m['grad_pro_volt']:.3f} °/V, max. Abw. {m['winkel_max_abw']:.2f}°, Verdrehung {m['verdrehung']:.2f}°")

    teilungen = {}
    for sk in SKALEN:
        cfg = INSTRUMENTE[sk['instr']]
        for dpi in (1200, 600):
            img, teil = zeichne(sk, cfg, mess[sk['instr']], dpi)
            cv = mit_rahmen(img, dpi)
            cv.save(os.path.join(OUT_SKALEN, f"{sk['name']}_{dpi}dpi.png"), dpi=(dpi, dpi))
            if dpi == 1200:
                a4_pdf([cv], os.path.join(OUT_SKALEN, f"{sk['name']}.pdf"), dpi,
                       f"Skala {sk['name']} – 60 × 35 mm – Schnitt an der Außenkante des Rahmens")
        if teil:
            teilungen[sk['name']] = teil
    with open(os.path.join(OUT_DATEN, 'teilungen_grad.json'), 'w') as fh:
        json.dump(teilungen, fh, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    main()
