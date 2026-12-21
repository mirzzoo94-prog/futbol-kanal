"""Futbol kanali boti: bir marta ishga tushadi, kerak bo'lsa jonli o'yinlarni kuzatib turadi.

Ishga tushirish:  python -m bot.main
Faqat sinov (hech narsa yuborilmaydi):  DRY_RUN=1 python -m bot.main
"""
import html
import os
import time
import traceback
from datetime import datetime, timedelta, timezone

from . import ai, holat, kontent, manbalar, rasm, telegram
from . import sozlamalar as S


def hozir():
    return datetime.now(timezone.utc)


def futbol_kuni(dt):
    """Tungi o'yinlar (06:00 gacha) oldingi kunga tegishli."""
    return (dt.astimezone(S.TZ) - timedelta(hours=6)).date()


def katta(o):
    return o["uy"]["id"] in S.KATTA or o["mehmon"]["id"] in S.KATTA


def toshkent(dt, f="%H:%M"):
    return dt.astimezone(S.TZ).strftime(f)


def belgi(h, kalit):
    return kalit in h["belgilar"]


def belgila(h, kalit):
    h["belgilar"][kalit] = time.time()


def kun_sanogi(h):
    k = hozir().astimezone(S.TZ).strftime("%Y-%m-%d")
    return h["kun"].setdefault(k, {"yangilik": 0})


def video_qatori(o):
    liga = S.BARCHA_LIGALAR[o["liga"]]
    qism = []
    if o.get("video"):
        qism.append(f'<a href="{o["video"]}">ESPN video</a>')
    if liga.get("youtube"):
        qism.append(f'<a href="{liga["youtube"]}">{liga["qisqa"]} rasmiy YouTube</a>')
    return ("▶️ Golni ko'rish: " + " | ".join(qism)) if qism else ""


def uz_oyinchilari(h, o):
    """Shu o'yindagi jamoalarda o'ynaydigan o'zbek futbolchilari: [(id, malumot), ...]"""
    jamoalar = (o["uy"]["id"], o["mehmon"]["id"])
    return [(i, p) for i, p in h.get("uzlar", {}).items() if p["jamoa_id"] in jamoalar]


def uz_teg(ism):
    return "#" + ism.split()[-1].replace("'", "")


def jamoa_hisobi(o, gacha):
    """gacha-chi golgacha (shu gol ham) hisob."""
    uy = sum(1 for g in o["gollar"][:gacha + 1] if g["jamoa"] == o["uy"]["id"])
    meh = sum(1 for g in o["gollar"][:gacha + 1] if g["jamoa"] == o["mehmon"]["id"])
    if gacha == len(o["gollar"]) - 1:  # oxirgi gol: rasmiy hisobga ishonamiz
        uy, meh = o["uy"]["hisob"], o["mehmon"]["hisob"]
    return uy, meh


def gol_izohi(g):
    if g["avtogol"]:
        return " (avtogol)"
    if g["penalti"]:
        return " (penalti)"
    return ""


# ---------------- O'yinlar ----------------

def gollar_qadami(h, o):
    if not katta(o) or o["holat"] not in ("in", "post"):
        return
    yangi_tugagan = o["boshlanish"] > hozir() - timedelta(hours=2, minutes=45)
    for i, g in enumerate(o["gollar"]):
        kalit = f"gol:{o['id']}:{g['oyinchi']}:{g['daqiqa']}"
        if belgi(h, kalit):
            continue
        belgila(h, kalit)
        if o["holat"] == "post" and not yangi_tugagan:
            continue  # bot o'chiq paytda bo'lgan eski o'yin
        if g.get("oyinchi_id") in h.get("uzlar", {}) and not g["avtogol"]:
            continue  # o'zbek futbolchisining goli alohida post bo'ladi (uz_gollar)
        uy, meh = jamoa_hisobi(o, i)
        u, m = o["uy"]["nom"], o["mehmon"]["nom"]
        if g["jamoa"] == o["uy"]["id"]:
            u = f"<u>{u}</u>"
        else:
            m = f"<u>{m}</u>"
        liga = S.BARCHA_LIGALAR[o["liga"]]
        matn = (f"⚽️ <b>GOL!</b> {g['daqiqa']}\n\n"
                f"<b>{u} {uy}:{meh} {m}</b>\n"
                f"👟 {g['oyinchi']}{gol_izohi(g)}\n\n"
                f"{liga['bayroq']} {liga['teg']}\n{video_qatori(o)}")
        telegram.xabar(matn)


def natija_qadami(h, o):
    if not katta(o) or not o["tugadi"]:
        return
    kalit = f"natija:{o['id']}"
    if belgi(h, kalit):
        return
    belgila(h, kalit)
    if o["boshlanish"] < hozir() - timedelta(hours=5):
        return
    u, m = o["uy"], o["mehmon"]
    qatorlar = []
    for j in (u, m):
        royxat = [f"{g['oyinchi']} {g['daqiqa']}{gol_izohi(g)}" for g in o["gollar"] if g["jamoa"] == j["id"]]
        if royxat:
            qatorlar.append(f"⚽️ {j['nom']}: " + ", ".join(royxat))
    if u["hisob"] > m["hisob"]:
        xulosa = f"🎉 {u['nom']} g'alaba qozondi!"
    elif u["hisob"] < m["hisob"]:
        xulosa = f"🎉 {m['nom']} g'alaba qozondi!"
    else:
        xulosa = "🤝 Durang!"
    liga = S.BARCHA_LIGALAR[o["liga"]]
    matn = (f"🏁 <b>O'yin yakunlandi</b>\n\n"
            f"<b>{u['nom']} {u['hisob']}:{m['hisob']} {m['nom']}</b>\n"
            + ("\n".join(qatorlar) + "\n" if qatorlar else "")
            + f"\n{xulosa}\n\n{liga['bayroq']} {liga['teg']}\n"
            + video_qatori(o).replace("Golni ko'rish", "Gollarni ko'rish"))
    telegram.xabar(matn)


def prevyu_qadami(h, o):
    if not katta(o) or o["holat"] != "pre":
        return
    qolgan = (o["boshlanish"] - hozir()).total_seconds()
    if not (0 < qolgan <= S.PREVYU_OLDIN):
        return
    kalit = f"prevyu:{o['id']}"
    if belgi(h, kalit):
        return
    belgila(h, kalit)
    liga = S.BARCHA_LIGALAR[o["liga"]]
    vaqt = toshkent(o["boshlanish"])
    jd = manbalar.jadval(o["liga"])
    matn = ai.prevyu(o, jd.get(o["uy"]["id"]), jd.get(o["mehmon"]["id"]), liga["nom"], vaqt)
    if not matn:
        matn = (f"🔥 <b>{o['uy']['nom']} — {o['mehmon']['nom']}</b>\n"
                f"🏆 {liga['nom']} · ⏰ {vaqt}\n\nSizningcha, kim yutadi? 👇")
    matn += f"\n\n{liga['bayroq']} {liga['teg']}"
    telegram.rasm(rasm.afisha(o), matn)
    telegram.sorovnoma(f"{o['uy']['nom']} — {o['mehmon']['nom']}: kim yutadi?",
                       [o["uy"]["nom"], "Durang", o["mehmon"]["nom"]])


def ertalab_qadami(h, oyinlar):
    t = hozir().astimezone(S.TZ)
    if (t.hour, t.minute) < S.ERTALAB:
        return
    bugun = t.date()
    kalit = f"ertalab:{bugun}"
    if belgi(h, kalit):
        return
    belgila(h, kalit)

    kecha = bugun - timedelta(days=1)
    asosiy = [o for o in oyinlar if o["liga"] in S.ERTALAB_LIGALAR]
    tugagan = [o for o in asosiy if futbol_kuni(o["boshlanish"]) == kecha and o["tugadi"]]
    if tugagan:
        bloklar = []
        for l in S.ERTALAB_LIGALAR:
            liga = S.BARCHA_LIGALAR[l]
            ol = sorted((o for o in tugagan if o["liga"] == l), key=lambda o: o["boshlanish"])
            if ol:
                q = "\n".join(f"{o['uy']['nom']} <b>{o['uy']['hisob']}:{o['mehmon']['hisob']}</b> {o['mehmon']['nom']}"
                              for o in ol)
                bloklar.append(f"{liga['bayroq']} <b>{liga['nom']}</b>\n{q}")
        telegram.xabar(f"📊 <b>Kechagi o'yinlar natijalari</b>\n\n" + "\n\n".join(bloklar)
                       + "\n\n#natijalar")

    bugungi = [o for o in asosiy if futbol_kuni(o["boshlanish"]) == bugun and o["holat"] == "pre"]
    if bugungi:
        kattalar = [o for o in bugungi if katta(o)]
        izoh = f"📅 <b>Bugungi o'yinlar</b> ({len(bugungi)} ta)\n"
        if kattalar:
            izoh += "\n🔥 Eng qiziqlari:\n" + "\n".join(
                f"⏰ {toshkent(o['boshlanish'])} {o['uy']['nom']} — {o['mehmon']['nom']}"
                for o in sorted(kattalar, key=lambda o: o["boshlanish"])[:6])
        izoh += "\n\nVaqtlar Toshkent bo'yicha.\n#bugun #afisha"
        telegram.rasm(rasm.kun_jadvali(bugungi), izoh)

    # O'zbek futbolchilari bugun qaysi o'yinlarda
    qatorlar = []
    for o in sorted(oyinlar, key=lambda o: o["boshlanish"]):
        uzlar = uz_oyinchilari(h, o)
        if uzlar and futbol_kuni(o["boshlanish"]) == bugun and o["holat"] == "pre":
            liga = S.BARCHA_LIGALAR[o["liga"]]
            ismlar = ", ".join(p["ism"] for _, p in uzlar)
            qatorlar.append(f"⏰ {toshkent(o['boshlanish'])} <b>{o['uy']['nom']} — {o['mehmon']['nom']}</b>\n"
                            f"    {liga['bayroq']} {liga['nom']}\n    👤 {ismlar}")
    if qatorlar:
        telegram.xabar("🇺🇿 <b>Bugun o'zbek futbolchilari maydonga tushishi mumkin</b>\n\n"
                       + "\n\n".join(qatorlar)
                       + "\n\nTarkiblar o'yindan 1 soat oldin e'lon qilinadi, kuzatib boring!\n#OzbekLegionerlar")


# ---------------- O'zbek futbolchilari ----------------

_tarkib_vaqti = {}


def _tarkib(o, oraliq=240):
    """Tarkibni ko'pi bilan har `oraliq` soniyada bir so'raydi."""
    if time.time() - _tarkib_vaqti.get(o["id"], 0) < oraliq:
        return None
    _tarkib_vaqti[o["id"]] = time.time()
    return manbalar.tarkib(o["liga"], o["id"])


def uz_tarkib_qadami(h, o):
    uzlar = uz_oyinchilari(h, o)
    if not uzlar or belgi(h, f"uz_tarkib:{o['id']}"):
        return
    qolgan = (o["boshlanish"] - hozir()).total_seconds()
    if not (-30 * 60 < qolgan <= 75 * 60) or o["holat"] == "post":
        return
    t = _tarkib(o)
    if not t:
        return  # hali e'lon qilinmagan
    belgila(h, f"uz_tarkib:{o['id']}")
    qatorlar, teglar = [], []
    for i, p in uzlar:
        if i not in t:
            continue
        holat_ = "asosiy tarkibda ✅" if t[i]["asosiy"] else "zaxirada 🪑"
        qatorlar.append(f"👤 <b>{p['ism']}</b> ({p['jamoa']}) — {holat_}")
        teglar.append(uz_teg(p["ism"]))
    if not qatorlar:
        return
    liga = S.BARCHA_LIGALAR[o["liga"]]
    asosiyda = any(t[i]["asosiy"] for i, _ in uzlar if i in t)
    sarlavha = "O'zbek futbolchisi maydonga tushadi!" if asosiyda else "O'zbek futbolchisi zaxirada"
    telegram.xabar(f"🇺🇿 <b>{sarlavha}</b>\n\n" + "\n".join(qatorlar)
                   + f"\n\n⚽ {o['uy']['nom']} — {o['mehmon']['nom']}\n"
                   f"{liga['bayroq']} {liga['nom']} · ⏰ {toshkent(o['boshlanish'])}\n\n"
                   + " ".join(teglar) + " #OzbekLegionerlar")


def uz_gollar_qadami(h, o):
    if o["holat"] not in ("in", "post"):
        return
    uzlar = dict(uz_oyinchilari(h, o))
    if not uzlar:
        return
    yangi_tugagan = o["boshlanish"] > hozir() - timedelta(hours=2, minutes=45)
    for i, g in enumerate(o["gollar"]):
        if g.get("oyinchi_id") not in uzlar or g["avtogol"]:
            continue
        kalit = f"uzgol:{o['id']}:{g['oyinchi_id']}:{g['daqiqa']}"
        if belgi(h, kalit):
            continue
        belgila(h, kalit)
        if o["holat"] == "post" and not yangi_tugagan:
            continue
        p = uzlar[g["oyinchi_id"]]
        uy, meh = jamoa_hisobi(o, i)
        liga = S.BARCHA_LIGALAR[o["liga"]]
        telegram.xabar(f"🇺🇿⚽️ <b>O'ZBEK FUTBOLCHISI GOL URDI!</b>\n\n"
                       f"👟 <b>{p['ism']}</b> {g['daqiqa']}{gol_izohi(g)}\n"
                       f"<b>{o['uy']['nom']} {uy}:{meh} {o['mehmon']['nom']}</b>\n\n"
                       f"{liga['bayroq']} {liga['nom']}\n"
                       + (video_qatori(o) + "\n" if video_qatori(o) else "")
                       + f"\n{uz_teg(p['ism'])} #OzbekLegionerlar")


def uz_natija_qadami(h, o):
    if not o["tugadi"]:
        return
    uzlar = uz_oyinchilari(h, o)
    if not uzlar or belgi(h, f"uz_natija:{o['id']}"):
        return
    if o["boshlanish"] < hozir() - timedelta(hours=5):
        belgila(h, f"uz_natija:{o['id']}")
        return
    t = _tarkib(o, oraliq=0)
    belgila(h, f"uz_natija:{o['id']}")
    if not t:
        return
    qatorlar, teglar = [], []
    for i, p in uzlar:
        x = t.get(i)
        if not x or not (x["asosiy"] or x["chiqdi"]):
            continue
        if x["asosiy"] and not x["almashdi"]:
            qism = "butun o'yin maydonda"
        elif x["asosiy"]:
            qism = "asosiy tarkibda boshladi, keyin almashtirildi"
        else:
            qism = "zaxiradan maydonga tushdi"
        if x["gol"]:
            qism += f", {x['gol']} ta gol ⚽️"
        if x["assist"]:
            qism += f", {x['assist']} ta golli uzatma 🅰️"
        qatorlar.append(f"👤 <b>{p['ism']}</b> — {qism}")
        teglar.append(uz_teg(p["ism"]))
    if not qatorlar:
        return
    liga = S.BARCHA_LIGALAR[o["liga"]]
    telegram.xabar(f"🇺🇿 <b>O'zbek futbolchilari: o'yin yakuni</b>\n\n"
                   f"🏁 <b>{o['uy']['nom']} {o['uy']['hisob']}:{o['mehmon']['hisob']} {o['mehmon']['nom']}</b>\n"
                   f"{liga['bayroq']} {liga['nom']}\n\n" + "\n".join(qatorlar)
                   + "\n\n" + " ".join(teglar) + " #OzbekLegionerlar")


def oyinlar_qadami(h, oyinlar):
    for o in oyinlar:
        for qadam in (gollar_qadami, natija_qadami, prevyu_qadami,
                      uz_tarkib_qadami, uz_gollar_qadami, uz_natija_qadami):
            try:
                qadam(h, o)
            except Exception:
                traceback.print_exc()
    try:
        ertalab_qadami(h, oyinlar)
    except Exception:
        traceback.print_exc()


# ---------------- Yangiliklar ----------------

def tunmi():
    soat = hozir().astimezone(S.TZ).hour
    return S.TUN[0] <= soat < S.TUN[1]


def yangilik_qadami(h):
    if tunmi():
        return
    if not S.GEMINI_KEY and not S.SINOV:
        print("GEMINI_API_KEY yo'q: yangiliklar o'tkazib yuborildi")
        return
    chegara = hozir() - timedelta(hours=12)
    hammasi = manbalar.yangiliklar()
    yangi = []
    for e in hammasi:
        if e["kalit"] in h["korilgan"]:
            continue
        if e["sana"] < chegara:
            h["korilgan"][e["kalit"]] = time.time()
            continue
        yangi.append(e)
    yangi.sort(key=lambda e: e["sana"], reverse=True)
    toplam = yangi[:12]
    print(f"Yangiliklar: jami {len(hammasi)}, yangi {len(yangi)}")

    if toplam:
        javob = ai.yangiliklarni_tayyorla(toplam, h["joylangan_sarlavhalar"])
        if javob is None and S.SINOV and not S.GEMINI_KEY:
            # kalitsiz sinov: AI o'rniga inglizcha sarlavhalar
            javob = [{"i": i, "ball": 7, "tur": "yangilik",
                      "post": f"📰 <b>{e['sarlavha']}</b>\n\n{e['matn']}\n\n(AI kaliti yo'q: matn tarjima qilinmagan)"}
                     for i, e in enumerate(toplam[:3])]
        if javob is not None:
            for e in toplam:
                h["korilgan"][e["kalit"]] = time.time()
            for j in javob:
                try:
                    i, ball = int(j.get("i", -1)), int(j.get("ball", 0))
                except (TypeError, ValueError):
                    continue
                if 0 <= i < len(toplam) and ball >= S.YANGILIK_MIN_BALL and j.get("post"):
                    e = toplam[i]
                    h["navbat"].append({"post": j["post"].strip(), "ball": ball, "link": e["link"],
                                        "sarlavha": e["sarlavha"], "manba": e["manba"],
                                        "vaqt": e["sana"].timestamp()})

    # navbatdan joylash
    h["navbat"] = [n for n in h["navbat"] if n["vaqt"] > time.time() - 10 * 3600]
    h["navbat"].sort(key=lambda n: (n["ball"], n["vaqt"]), reverse=True)
    sanoq = kun_sanogi(h)
    joylandi = 0
    while h["navbat"] and sanoq["yangilik"] < S.YANGILIK_KUNIGA and joylandi < 2:
        n = h["navbat"][0]
        oraliq = S.SHOSHILINCH_ORALIQ if n["ball"] >= 9 else S.YANGILIK_ORALIQ
        if not S.SINOV and time.time() - h["oxirgi_yangilik"] < oraliq:
            break
        h["navbat"].pop(0)
        matn = n["post"] + f'\n\n🔗 <a href="{html.escape(n["link"])}">Manba: {n["manba"]}</a>'
        telegram.xabar(matn, havola=n["link"])
        h["oxirgi_yangilik"] = time.time()
        h["joylangan_sarlavhalar"].append(n["sarlavha"])
        sanoq["yangilik"] += 1
        joylandi += 1


# ---------------- Asosiy sikl ----------------

def kuzatiladi(h, o):
    """Jonli kuzatiladigan o'yin: katta jamoa yoki o'zbek futbolchisi bor."""
    return katta(o) or bool(uz_oyinchilari(h, o))


def jonli_kerak(h, oyinlar):
    for o in oyinlar:
        if not kuzatiladi(h, o):
            continue
        if o["holat"] == "in":
            return True
        if o["holat"] == "pre" and 0 < (o["boshlanish"] - hozir()).total_seconds() < 20 * 60:
            return True
    return False


def yangilash(h, oyinlar):
    """Jonli kuzatiladigan o'yinlarni tezkor yangilash."""
    juftlar = {(o["liga"], (o["boshlanish"] - timedelta(hours=5)).strftime("%Y%m%d"))
               for o in oyinlar if kuzatiladi(h, o) and o["holat"] in ("in", "pre")
               and (o["boshlanish"] - hozir()).total_seconds() < 20 * 60}
    yangi = {o["id"]: o for o in manbalar.oyinlar(juftlar)}
    return [yangi.get(o["id"], o) for o in oyinlar]


def uz_royxatini_yangila(h):
    """O'zbek futbolchilari ro'yxatini kuniga bir marta yangilaydi."""
    if h.get("uzlar") and time.time() - h.get("uz_skan", 0) < 20 * 3600:
        return
    topildi = manbalar.uz_futbolchilar()
    if topildi:  # ESPN ishlamay qolsa eski ro'yxat saqlanadi
        h["uzlar"] = topildi
        h["uz_skan"] = time.time()
    print("O'zbek futbolchilari:", ", ".join(f"{p['ism']} ({p['jamoa']})" for p in h.get("uzlar", {}).values()))


def main():
    h = holat.yukla()
    boshlanish = time.time()
    oxirgi_toliq = oxirgi_yangilik = oxirgi_push = 0
    oyinlar = []
    print("SINOV rejimi (hech narsa yuborilmaydi)" if S.SINOV else f"Kanal: {S.KANAL}")
    try:
        uz_royxatini_yangila(h)
    except Exception:
        traceback.print_exc()
    while True:
        try:
            if time.time() - oxirgi_toliq >= 600 or not oyinlar:
                oyinlar = manbalar.hamma_oyinlar()
                oxirgi_toliq = time.time()
                print(f"O'yinlar: {len(oyinlar)} ta, katta: {sum(katta(o) for o in oyinlar)}, "
                      f"o'zbekli: {sum(bool(uz_oyinchilari(h, o)) for o in oyinlar)}")
            else:
                oyinlar = yangilash(h, oyinlar)
            oyinlar_qadami(h, oyinlar)
        except Exception:
            traceback.print_exc()
        try:
            kontent.kontent_qadami(h)
        except Exception:
            traceback.print_exc()
        if time.time() - oxirgi_yangilik >= 600:
            try:
                yangilik_qadami(h)
            except Exception:
                traceback.print_exc()
            oxirgi_yangilik = time.time()
        holat.saqla(h)

        if (os.environ.get("BIR_MARTA") or not jonli_kerak(h, oyinlar)
                or time.time() - boshlanish > S.JONLI_MAX):
            break
        if time.time() - oxirgi_push > 600:
            holat.github_push()
            oxirgi_push = time.time()
        time.sleep(60)
    holat.saqla(h)
    holat.github_push()
    print("Tugadi.")


if __name__ == "__main__":
    main()
