"""Kunlik maxsus kontent: viktorinalar, karyera diagrammalari, afsona va hozirgi yulduz taqqoslashi.

Faktlar faqat ochiq manbalardan olinadi (Vikipediya kartochkasi, ESPN statistikasi).
Sun'iy intellekt raqam o'ylab topmasligi uchun viktorina savollari ham shu raqamlardan tuziladi.
"""
import json
import random
import re
import time
import traceback
import urllib.parse
from datetime import datetime, timezone

from . import ai, rasm, telegram, vikipediya
from . import sozlamalar as S
from .manbalar import olish

# (soat, daqiqa, turi) — Toshkent vaqti
JADVAL = [(11, 0, "viktorina"), (14, 0, "diagramma"), (17, 0, "taqqoslash"), (20, 30, "viktorina2")]

# Afsona va hozirgi yulduz juftlari (Vikipediya sahifa nomlari)
JUFTLAR = [
    ("Thierry Henry", "Kylian Mbappé"), ("Ronaldinho", "Lamine Yamal"),
    ("Ronaldo (Brazilian footballer)", "Erling Haaland"), ("Zinedine Zidane", "Jude Bellingham"),
    ("Xavi", "Pedri"), ("Paolo Maldini", "Virgil van Dijk"), ("Kaká", "Jamal Musiala"),
    ("Didier Drogba", "Victor Osimhen"), ("Steven Gerrard", "Declan Rice"), ("Frank Lampard", "Cole Palmer"),
    ("Wayne Rooney", "Harry Kane"), ("Arjen Robben", "Mohamed Salah"), ("Andrés Iniesta", "Florian Wirtz"),
    ("David Beckham", "Bukayo Saka"), ("Francesco Totti", "Lautaro Martínez"),
    ("Samuel Eto'o", "Viktor Gyökeres"), ("Franck Ribéry", "Michael Olise"), ("Carles Puyol", "William Saliba"),
    ("Roberto Carlos", "Achraf Hakimi"), ("Zlatan Ibrahimović", "Alexander Isak"),
    ("Gianluigi Buffon", "Gianluigi Donnarumma"), ("Andrea Pirlo", "Rodri (footballer, born 1996)"),
    ("Raúl (footballer)", "Vinícius Júnior"), ("Luís Figo", "Raphinha"),
]

# Karyera diagrammasi uchun hozirgi yulduzlar (ESPN qidiruvidagi ism)
YULDUZLAR = [
    "Erling Haaland", "Kylian Mbappe", "Harry Kane", "Mohamed Salah", "Lamine Yamal", "Vinicius Junior",
    "Jude Bellingham", "Bukayo Saka", "Cole Palmer", "Lautaro Martinez", "Florian Wirtz", "Jamal Musiala",
    "Ousmane Dembele", "Raphinha", "Alexander Isak", "Victor Osimhen", "Viktor Gyokeres", "Michael Olise",
    "Khvicha Kvaratskhelia", "Rafael Leao", "Phil Foden", "Martin Odegaard", "Pedri", "Federico Valverde",
]

KLUB_UZ = {
    "Barcelona": "Barselona", "Manchester United": "Manchester Yunayted", "Manchester City": "Manchester Siti",
    "Liverpool": "Liverpul", "Chelsea": "Chelsi", "Juventus": "Yuventus", "Bayern Munich": "Bavariya",
    "Paris Saint-Germain": "PSJ", "Tottenham Hotspur": "Tottenxem", "Atlético Madrid": "Atletiko Madrid",
    "Borussia Dortmund": "Borussiya Dortmund", "Inter Milan": "Inter", "AC Milan": "Milan",
    "Marseille": "Marsel", "Monaco": "Monako", "Newcastle United": "Nyukasl", "Bayer Leverkusen": "Bayer Leverkuzen",
    "Napoli": "Napoli", "Roma": "Roma", "Sevilla": "Sevilya", "Valencia": "Valensiya", "Everton": "Everton",
    "Lazio": "Latsio", "Galatasaray": "Galatasaray", "Fenerbahçe": "Fenerbaxche", "Porto": "Porto",
    "Benfica": "Benfika", "Sporting CP": "Sporting", "Ajax": "Ayaks", "Lyon": "Lion",
}
DAVLAT_UZ = {
    "France": "Fransiya", "Brazil": "Braziliya", "Spain": "Ispaniya", "England": "Angliya", "Italy": "Italiya",
    "Germany": "Germaniya", "Portugal": "Portugaliya", "Netherlands": "Niderlandiya", "Norway": "Norvegiya",
    "Belgium": "Belgiya", "Egypt": "Misr", "Nigeria": "Nigeriya", "Ivory Coast": "Kot-d'Ivuar",
    "Cameroon": "Kamerun", "Sweden": "Shvetsiya", "Croatia": "Xorvatiya", "Uruguay": "Urugvay",
    "Morocco": "Marokash", "Georgia": "Gruziya", "Argentina": "Argentina",
}
KATTA_KLUBLAR = ["Real Madrid", "Barcelona", "Manchester United", "Liverpool", "Bayern Munich", "Juventus",
                 "AC Milan", "Inter Milan", "Chelsea", "Arsenal", "Paris Saint-Germain", "Manchester City",
                 "Atlético Madrid", "Borussia Dortmund"]


def klub(n):
    return KLUB_UZ.get(n, n)


def davlat(n):
    return DAVLAT_UZ.get(n, n)


def hozir_t():
    return datetime.now(timezone.utc).astimezone(S.TZ)


def _k(h):
    return h.setdefault("kontent", {"juft_i": 0, "yulduz_i": 0, "viktorinalar": [], "wiki": {}})


def wiki(h, sarlavha):
    """Vikipediya kartochkasi, bir hafta keshda saqlanadi."""
    kesh = _k(h)["wiki"]
    x = kesh.get(sarlavha)
    if x and time.time() - x["vaqt"] < 7 * 86400:
        return x["k"]
    k = vikipediya.kartochka(sarlavha)
    if k:
        kesh[sarlavha] = {"vaqt": time.time(), "k": k}
    return k


# ---------------- Viktorina ----------------

def _yil(yillar):
    m = re.match(r"(\d{4})", yillar or "")
    return int(m.group(1)) if m else None


def _raqam_variantlar(togri, son=3):
    """To'g'ri javobga yaqin, lekin farqli soxta variantlar."""
    vs = set()
    qadamlar = [max(2, round(togri * x)) for x in (0.15, 0.25, 0.35)] + [3, 5, 7]
    random.shuffle(qadamlar)
    for q in qadamlar:
        for belgi in random.sample([1, -1], 2):
            v = togri + belgi * q
            if v > 0 and v != togri:
                vs.add(v)
        if len(vs) >= son:
            break
    return random.sample(sorted(vs), son)


def viktorina_tuz(k):
    """Bitta futbolchi kartochkasidan savol tuzadi: (kalit, savol, variantlar, togri_index, izoh) yoki None."""
    ism = k["ism"]
    klublar = [x for x in k["klublar"] if not x["ijara"] and x["oyin"]]
    turlar = []
    # 1) qaysi klubda eng ko'p gol
    takrorsiz = {}
    for x in klublar:
        takrorsiz[x["klub"]] = takrorsiz.get(x["klub"], 0) + (x["gol"] or 0)
    if len(takrorsiz) >= 3:
        tartib = sorted(takrorsiz.items(), key=lambda t: -t[1])
        if tartib[0][1] > tartib[1][1] and tartib[0][1] >= 5:
            variantlar = [t[0] for t in tartib[:4]]
            togri = tartib[0][0]
            turlar.append((f"eng_kop:{ism}", f"{ism} chempionat o'yinlarida qaysi klub safida eng ko'p gol urgan?",
                           [klub(v) for v in variantlar], klub(togri),
                           f"{klub(togri)} safida {tartib[0][1]} ta gol (Vikipediya, faqat chempionat)."))
    # 2) terma jamoada nechta gol
    t = k.get("terma")
    if t and t["gol"] and t["gol"] >= 5:
        variantlar = [t["gol"]] + _raqam_variantlar(t["gol"])
        turlar.append((f"terma_gol:{ism}", f"{ism} {davlat(t['jamoa'])} terma jamoasi safida nechta gol urgan?",
                       [str(v) for v in variantlar], str(t["gol"]),
                       f"{t['oyin']} o'yinda {t['gol']} ta gol ({t['yillar']}). Manba: Vikipediya."))
    # 3) qaysi klubda o'ynamagan
    oynagan = {x["klub"] for x in k["klublar"]}
    katta_oynagan = [c for c in oynagan if c in KATTA_KLUBLAR] or list(oynagan)
    begona = [c for c in KATTA_KLUBLAR if c not in oynagan]
    if len(oynagan) >= 3 and begona:
        uch = random.sample(sorted(oynagan), 3)
        yolgon = random.choice(begona)
        turlar.append((f"oynamagan:{ism}:{yolgon}", f"{ism} qaysi klubda HECH QACHON o'ynamagan?",
                       [klub(c) for c in uch] + [klub(yolgon)], klub(yolgon),
                       f"{ism} o'ynagan klublar: " + ", ".join(klub(c) for c in sorted(oynagan))[:150]))
    # 4) qaysi yili klubga o'tgan
    for x in klublar:
        y = _yil(x["yillar"])
        if y and x["klub"] in KATTA_KLUBLAR and x["oyin"] >= 20:
            variantlar = [y] + random.sample([y - 3, y - 2, y - 1, y + 1, y + 2], 3)
            turlar.append((f"yil:{ism}:{x['klub']}", f"{ism} {klub(x['klub'])} klubiga qaysi yili o'tgan?",
                           [str(v) for v in variantlar], str(y),
                           f"{klub(x['klub'])}: {x['yillar']}, {x['oyin']} o'yin, {x['gol']} gol (chempionat)."))
            break
    if not turlar:
        return None
    kalit, savol, variantlar, togri, izoh = random.choice(turlar)
    if len(set(variantlar)) != len(variantlar):
        return None
    random.shuffle(variantlar)
    return kalit, savol, variantlar, variantlar.index(togri), izoh


def viktorina(h):
    kk = _k(h)
    ismlar = [n for juft in JUFTLAR for n in juft]
    random.shuffle(ismlar)
    for n in ismlar[:12]:
        k = wiki(h, n)
        if not k:
            continue
        for _ in range(4):
            v = viktorina_tuz(k)
            if v and v[0] not in kk["viktorinalar"]:
                kalit, savol, variantlar, togri, izoh = v
                telegram.viktorina("🧠 " + savol, variantlar, togri, izoh)
                kk["viktorinalar"] = (kk["viktorinalar"] + [kalit])[-300:]
                return True
    return False


# ---------------- Karyera diagrammasi ----------------

ESPN_UA = "https://site.web.api.espn.com/apis/common/v3/sports/soccer/athletes/"


def espn_id(ism):
    q = urllib.parse.quote(ism)
    d = json.loads(olish(f"https://site.web.api.espn.com/apis/search/v2?query={q}&limit=5"))
    for r in d.get("results", []):
        if r.get("type") != "player":
            continue
        for c in r.get("contents", []):
            m = re.match(r"s:600~a:(\d+)", c.get("uid", ""))
            if m:
                return m.group(1), c.get("displayName", ism)
    return None, ism


def karyera(aid):
    """ESPN: klublardagi chempionat mavsumlari -> [{mavsum, klub, liga, gol, assist, oyin}]"""
    asosiy = json.loads(olish(ESPN_UA + aid))
    fuqarolik = asosiy.get("athlete", {}).get("citizenship", "")
    d = json.loads(olish(ESPN_UA + aid + "/stats"))
    jamoalar = next((f["options"] for f in d.get("filters", []) if f.get("name") == "team"), [])
    natija = {}
    for j in jamoalar:
        nom = j.get("displayValue", "")
        if (fuqarolik and fuqarolik.lower() in nom.lower()) or re.search(r"\bU-?\d\d\b|Olympic", nom):
            continue
        try:
            dd = json.loads(olish(ESPN_UA + aid + "/stats?team=" + j["value"]))
        except Exception as e:
            print("statistika o'qilmadi:", nom, e)
            continue
        for c in dd.get("categories", []):
            yorliq = c.get("labels", [])
            if "G" not in yorliq or "A" not in yorliq:
                continue
            ig, ia = yorliq.index("G"), yorliq.index("A")
            ist = yorliq.index("STRT") if "STRT" in yorliq else None
            for s in c.get("statistics", []):
                nomi = s.get("season", {}).get("displayName", "")
                m = re.match(r"(\d{4})(?:-(\d{2}))?\s+(.*)", nomi)
                if not m:
                    continue
                kalit = (m.group(1), j["value"])
                mavsum = f"{m.group(1)[2:]}/{m.group(2)}" if m.group(2) else m.group(1)
                try:
                    natija[kalit] = {"mavsum": mavsum, "yil": int(m.group(1)), "klub": nom, "liga": m.group(3),
                                     "gol": int(float(s["stats"][ig])), "assist": int(float(s["stats"][ia])),
                                     "oyin": int(float(s["stats"][ist])) if ist is not None else None}
                except (ValueError, IndexError):
                    continue
    # mavsum o'rtasida klub almashsa, avval eski klub chiqsin
    birinchi = {}
    for x in natija.values():
        birinchi[x["klub"]] = min(birinchi.get(x["klub"], 9999), x["yil"])
    return sorted(natija.values(), key=lambda x: (x["yil"], birinchi[x["klub"]]))[-10:]


def diagramma(h):
    kk = _k(h)
    for urinish in range(3):
        ism = YULDUZLAR[kk["yulduz_i"] % len(YULDUZLAR)]
        kk["yulduz_i"] += 1
        try:
            aid, toliq = espn_id(ism)
            if not aid:
                continue
            mavsumlar = karyera(aid)
        except Exception:
            traceback.print_exc()
            continue
        if len(mavsumlar) < 3:
            continue
        eng = max(mavsumlar, key=lambda x: x["gol"])
        jami_g = sum(x["gol"] for x in mavsumlar)
        jami_a = sum(x["assist"] for x in mavsumlar)
        klublar = []
        for x in mavsumlar:
            if not klublar or klublar[-1] != x["klub"]:
                klublar.append(x["klub"])
        png = rasm.karyera_diagramma(toliq, mavsumlar)
        teg = "#" + re.sub(r"[^A-Za-z]", "", toliq.split()[-1])
        izoh = (f"📈 <b>{toliq}: mavsumlar bo'yicha gol va assistlar</b>\n\n"
                f"🔥 Eng yaxshi mavsumi: <b>{eng['mavsum']}</b> — {eng['gol']} gol ({klub(eng['klub'])})\n"
                f"⚽ Jami: {jami_g} gol, 🅰️ {jami_a} assist ({len(mavsumlar)} mavsum)\n"
                f"🏟 Klublar: {' → '.join(klub(c) for c in klublar)}\n\n"
                f"Faqat chempionat o'yinlari. Oxirgi mavsum hali davom etmoqda.\n"
                f"Manba: ESPN\n\n{teg} #statistika")
        telegram.rasm(png, izoh)
        return True
    return False


# ---------------- Afsona va hozirgi yulduz ----------------

def _korsatkichlar(k):
    t = k.get("terma") or {}
    oyin, gol = k["jami_oyin"], k["jami_gol"]
    return {
        "Klub o'yinlari": oyin,
        "Klub gollari": gol,
        "O'yin boshiga gol": round(gol / oyin, 2) if oyin else 0,
        "Terma: o'yinlar": t.get("oyin") or 0,
        "Terma: gollar": t.get("gol") or 0,
    }


def taqqoslash_matni(a, b, ka, kb, yosh_b):
    """AI'siz, faqat raqamlardan tuzilgan matn (xato chiqmasligi uchun)."""
    def qator(belgi, k, kk, qavs):
        oyin, gol, nisbat = kk["Klub o'yinlari"], kk["Klub gollari"], kk["O'yin boshiga gol"]
        return f"{belgi} <b>{k['ism']}</b> ({qavs}): {oyin} o'yin, {gol} gol, har o'yinda {nisbat:g} gol"
    matn = [f"⚖️ <b>{a['ism']} vs {b['ism']}</b>", ""]
    matn.append(qator("🔵", a, ka, f"{a['tugilgan']}-yilda tug'ilgan" if a.get("tugilgan") else "afsona"))
    matn.append(qator("🟠", b, kb, f"{yosh_b} yosh" if yosh_b else "hozirgi yulduz"))
    matn.append("")
    ra, rb = ka["O'yin boshiga gol"], kb["O'yin boshiga gol"]
    if ra != rb:
        matn.append(f"📊 O'yin boshiga gol bo'yicha <b>{a['ism'] if ra > rb else b['ism']}</b> oldinda.")
    farq = ka["Klub gollari"] - kb["Klub gollari"]
    if farq > 0:
        matn.append(f"⏳ {b['ism']} {a['ism']}ning gollar soniga yetishi uchun yana <b>{farq}</b> ta gol urishi kerak.")
    elif farq < 0:
        matn.append(f"🚀 {b['ism']} gollar soni bo'yicha allaqachon {a['ism']}dan {-farq} ta oldinda!")
    if a.get("terma") and b.get("terma"):
        matn.append(f"🌍 Terma jamoa: {a['ism']} — {a['terma']['oyin']} o'yin, {a['terma']['gol']} gol; "
                    f"{b['ism']} — {b['terma']['oyin']} o'yin, {b['terma']['gol']} gol.")
    matn += ["", "Sizningcha, kim zo'rroq? Ovoz bering 👇", "",
             "Manba: Vikipediya (faqat chempionat o'yinlari)", "#afsonalar #taqqoslash"]
    return "\n".join(matn)


def taqqoslash(h):
    kk = _k(h)
    for urinish in range(3):
        afsona_n, hozirgi_n = JUFTLAR[kk["juft_i"] % len(JUFTLAR)]
        kk["juft_i"] += 1
        a, b = wiki(h, afsona_n), wiki(h, hozirgi_n)
        if not a or not b or not a["jami_oyin"] or not b["jami_oyin"]:
            continue
        ka, kb = _korsatkichlar(a), _korsatkichlar(b)
        yosh_b = hozir_t().year - b["tugilgan"] if b.get("tugilgan") else None
        uz = lambda k: {**k, "terma": {**k["terma"], "jamoa": davlat(k["terma"]["jamoa"])} if k.get("terma") else None}
        png = rasm.taqqoslash_kartasi(uz(a), uz(b), ka, kb, yosh_b)
        telegram.rasm(png, taqqoslash_matni(a, b, ka, kb, yosh_b))
        telegram.sorovnoma(f"Sizningcha, kim zo'rroq: {a['ism']} yoki {b['ism']}?",
                           [a["ism"], b["ism"]])
        return True
    return False


# ---------------- Jadval ----------------

ISHLAR = {"viktorina": viktorina, "viktorina2": viktorina, "diagramma": diagramma, "taqqoslash": taqqoslash}


def kontent_qadami(h):
    t = hozir_t()
    for soat, daqiqa, tur in JADVAL:
        boshlanish = t.replace(hour=soat, minute=daqiqa, second=0, microsecond=0)
        kechikish = (t - boshlanish).total_seconds()
        if not (0 <= kechikish < 3 * 3600):
            continue
        kalit = f"kontent:{tur}:{t.date()}"
        if kalit in h["belgilar"]:
            continue
        h["belgilar"][kalit] = time.time()  # xato bo'lsa ham qayta-qayta urinmasin
        try:
            print("Kontent:", tur, "->", ISHLAR[tur](h))
        except Exception:
            traceback.print_exc()
