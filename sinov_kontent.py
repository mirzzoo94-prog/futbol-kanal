"""Kunlik kontentni sinash (hech narsa yuborilmaydi): python sinov_kontent.py"""
import os
import random

os.environ["DRY_RUN"] = "1"
from bot import kontent, holat

h = holat.yukla()
random.seed(int.from_bytes(os.urandom(4), "little"))
for _ in range(3):
    kontent.viktorina(h)
kontent._k(h)["yulduz_i"] = 0
kontent.diagramma(h)
kontent._k(h)["juft_i"] = 0
kontent.taqqoslash(h)
holat.saqla(h)
