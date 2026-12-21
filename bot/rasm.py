"""Afisha rasmlarini chizish."""
import io
import os

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from . import sozlamalar as S
from .manbalar import olish

SHRIFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shrift")
QALIN = os.path.join(SHRIFT, "Montserrat-ExtraBold.ttf")
ORTA = os.path.join(SHRIFT, "Montserrat-SemiBold.ttf")

OYLAR = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust",
         "sentabr", "oktabr", "noyabr", "dekabr"]
KUNLAR = ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"]

TO_Q = (11, 18, 32)
YASHIL = (0, 200, 120)
OQ = (255, 255, 255)
KULRANG = (170, 180, 195)

_logo_kesh = {}


def shrift(yol, olcham):
    return ImageFont.truetype(yol, olcham)


def sana_matni(dt):
    t = dt.astimezone(S.TZ)
    return f"{t.day}-{OYLAR[t.month - 1]}, {KUNLAR[t.weekday()]}"


def _fon(en, boy):
    img = Image.new("RGB", (en, boy), TO_Q)
    d = ImageDraw.Draw(img)
    for y in range(boy):  # yuqoridan pastga gradient
        k = y / boy
        d.line([(0, y), (en, y)], fill=(int(11 + 4 * k), int(18 + 40 * k), int(32 + 10 * k)))
    # maydon chiziqlari (xira)
    q = Image.new("RGBA", (en, boy), (0, 0, 0, 0))
    qd = ImageDraw.Draw(q)
    rang = (255, 255, 255, 18)
    qd.line([(en // 2, 0), (en // 2, boy)], fill=rang, width=4)
    r = min(en, boy) // 4
    qd.ellipse([en // 2 - r, boy // 2 - r, en // 2 + r, boy // 2 + r], outline=rang, width=4)
    qd.rectangle([-10, boy // 2 - r * 1.3, en * 0.13, boy // 2 + r * 1.3], outline=rang, width=4)
    qd.rectangle([en * 0.87, boy // 2 - r * 1.3, en + 10, boy // 2 + r * 1.3], outline=rang, width=4)
    img.paste(q, (0, 0), q)
    return img


def logo(url, olcham):
    kalit = (url, olcham)
    if kalit in _logo_kesh:
        return _logo_kesh[kalit]
    l = None
    try:
        l = Image.open(io.BytesIO(olish(url))).convert("RGBA")
        l.thumbnail((olcham, olcham), Image.LANCZOS)
    except Exception as e:
        print("logo yuklanmadi:", url, e)
    _logo_kesh[kalit] = l
    return l


def _logo_qoy(img, l, markaz, olcham, nom):
    x, y = markaz
    if l is None:  # logo bo'lmasa: doira ichida bosh harf
        d = ImageDraw.Draw(img)
        d.ellipse([x - olcham // 2, y - olcham // 2, x + olcham // 2, y + olcham // 2], fill=(40, 60, 90))
        d.text((x, y), nom[:1], font=shrift(QALIN, olcham // 2), fill=OQ, anchor="mm")
        return
    # yengil soya, logo qorong'i fonda ham ko'rinsin
    soya = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(soya).ellipse([x - olcham * 0.62, y - olcham * 0.62, x + olcham * 0.62, y + olcham * 0.62],
                                 fill=(255, 255, 255, 38))
    soya = soya.filter(ImageFilter.GaussianBlur(olcham // 8))
    img.paste(soya, (0, 0), soya)
    img.paste(l, (x - l.width // 2, y - l.height // 2), l)


def _sigdir(d, matn, yol, olcham, en_max):
    while olcham > 18 and d.textlength(matn, font=shrift(yol, olcham)) > en_max:
        olcham -= 2
    return shrift(yol, olcham)


def _png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


def afisha(oyin):
    """Bitta katta o'yin uchun afisha (1280x720)."""
    EN, BOY = 1280, 720
    img = _fon(EN, BOY)
    d = ImageDraw.Draw(img)
    liga = S.LIGALAR[oyin["liga"]]
    d.text((EN // 2, 62), liga["nom"].upper(), font=shrift(QALIN, 34), fill=YASHIL, anchor="mm")
    d.text((EN // 2, 108), "O'YIN KUNI", font=shrift(ORTA, 24), fill=KULRANG, anchor="mm")

    for jamoa, x in ((oyin["uy"], 300), (oyin["mehmon"], EN - 300)):
        _logo_qoy(img, logo(jamoa["logo"], 230), (x, 330), 230, jamoa["nom"])
        f = _sigdir(d, jamoa["nom"].upper(), QALIN, 40, 440)
        d.text((x, 500), jamoa["nom"].upper(), font=f, fill=OQ, anchor="mm")

    vaqt = oyin["boshlanish"].astimezone(S.TZ).strftime("%H:%M")
    d.text((EN // 2, 300), vaqt, font=shrift(QALIN, 84), fill=OQ, anchor="mm")
    d.text((EN // 2, 372), "Toshkent vaqti", font=shrift(ORTA, 22), fill=KULRANG, anchor="mm")

    d.rectangle([0, BOY - 120, EN, BOY], fill=(0, 0, 0))
    d.text((EN // 2, BOY - 78), sana_matni(oyin["boshlanish"]).upper(), font=shrift(QALIN, 30),
           fill=OQ, anchor="mm")
    if oyin.get("stadion"):
        d.text((EN // 2, BOY - 38), oyin["stadion"], font=shrift(ORTA, 22), fill=KULRANG, anchor="mm")
    if S.KANAL_IMZO:
        d.text((EN - 30, 30), S.KANAL_IMZO, font=shrift(ORTA, 22), fill=KULRANG, anchor="ra")
    return _png(img)


def kun_jadvali(oyinlar, sarlavha="BUGUNGI O'YINLAR"):
    """Kunning barcha o'yinlari ro'yxati (chempionatlar bo'yicha)."""
    EN = 1080
    guruhlar = {}
    for o in sorted(oyinlar, key=lambda o: o["boshlanish"]):
        guruhlar.setdefault(o["liga"], []).append(o)
    tartib = [l for l in S.LIGALAR if l in guruhlar]
    QATOR, LIGA_Q, BOSH = 84, 74, 210
    BOY = BOSH + sum(LIGA_Q + QATOR * len(guruhlar[l]) for l in tartib) + 90
    img = _fon(EN, BOY)
    d = ImageDraw.Draw(img)
    d.text((EN // 2, 80), sarlavha, font=shrift(QALIN, 56), fill=OQ, anchor="mm")
    sana = sana_matni(oyinlar[0]["boshlanish"]) if oyinlar else ""
    d.text((EN // 2, 140), f"{sana} · Toshkent vaqti", font=shrift(ORTA, 26), fill=YASHIL, anchor="mm")
    y = BOSH
    for l in tartib:
        d.text((50, y + LIGA_Q // 2), S.LIGALAR[l]["nom"].upper(), font=shrift(QALIN, 26), fill=YASHIL, anchor="lm")
        y += LIGA_Q
        for o in guruhlar[l]:
            katta = o["uy"]["id"] in S.KATTA or o["mehmon"]["id"] in S.KATTA
            d.rounded_rectangle([40, y + 6, EN - 40, y + QATOR - 6], radius=16,
                                fill=(16, 70, 52) if katta else (20, 32, 50),
                                outline=YASHIL if katta else (50, 70, 95), width=2)
            yc = y + QATOR // 2
            vaqt = o["boshlanish"].astimezone(S.TZ).strftime("%H:%M")
            d.text((70, yc), vaqt, font=shrift(QALIN, 28), fill=YASHIL if katta else OQ, anchor="lm")
            rang = OQ if katta else (215, 222, 232)
            _logo_qoy(img, logo(o["uy"]["logo"], 50), (215, yc), 50, o["uy"]["nom"])
            fu = _sigdir(d, o["uy"]["nom"], ORTA, 28, 300)
            d.text((255, yc), o["uy"]["nom"], font=fu, fill=rang, anchor="lm")
            d.text((EN // 2 + 85, yc), "—", font=shrift(ORTA, 28), fill=KULRANG, anchor="mm")
            _logo_qoy(img, logo(o["mehmon"]["logo"], 50), (EN - 75, yc), 50, o["mehmon"]["nom"])
            fm = _sigdir(d, o["mehmon"]["nom"], ORTA, 28, 300)
            d.text((EN - 115, yc), o["mehmon"]["nom"], font=fm, fill=rang, anchor="rm")
            y += QATOR
    if S.KANAL_IMZO:
        d.text((EN // 2, BOY - 45), S.KANAL_IMZO, font=shrift(ORTA, 26), fill=KULRANG, anchor="mm")
    return _png(img)
