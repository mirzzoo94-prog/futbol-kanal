"""O'yin postlarini sinash: o'tgan o'yinlarni 'hozir' bo'layotgandek ko'rsatadi.
Ishga tushirish: DRY_RUN=1 python sinov_oyinlar.py 20261220
"""
import os
import sys
from datetime import timedelta

os.environ["DRY_RUN"] = "1"
from bot import main, manbalar, holat
from bot import sozlamalar as S

sana = sys.argv[1] if len(sys.argv) > 1 else "20261220"
oyinlar = manbalar.oyinlar([(l, sana) for l in S.LIGALAR])
kattalar = [o for o in oyinlar if main.katta(o) and o["tugadi"]]
print(f"{len(oyinlar)} o'yin, {len(kattalar)} katta tugagan")
h = holat.yukla()
h["belgilar"] = {}

o = kattalar[0]
asl = main.hozir
# 1) prevyu: o'yindan 2 soat oldin
main.hozir = lambda: o["boshlanish"] - timedelta(hours=2)
p = dict(o, holat="pre", tugadi=False, gollar=[])
main.prevyu_qadami(h, p)
# 2) gollar: o'yin paytida
main.hozir = lambda: o["boshlanish"] + timedelta(minutes=95)
main.gollar_qadami(h, dict(o, holat="in", tugadi=False))
# 3) natija
main.natija_qadami(h, o)
# 4) ertalab: natijalar va o'sha kungi jadval
main.hozir = lambda: o["boshlanish"].replace(hour=4, minute=0) + timedelta(days=1)
main.ertalab_qadami(h, oyinlar)
kun = [dict(x, holat="pre", tugadi=False) for x in oyinlar]
main.hozir = lambda: o["boshlanish"].replace(hour=4, minute=0)
h["belgilar"] = {}
main.ertalab_qadami(h, kun)
