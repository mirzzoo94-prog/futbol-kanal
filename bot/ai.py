"""Gemini orqali o'zbekcha matn yozish."""
import json
import time
import urllib.error
import urllib.request

from . import sozlamalar as S

USLUB = """Sen o'zbek tilidagi Telegram futbol kanalining tajribali muharririsan.
Kanal Yevropaning top-5 chempionati (Angliya, Ispaniya, Italiya, Germaniya, Fransiya) haqida.
Qoidalar:
- Faqat o'zbek tilida, lotin alifbosida yoz. Tutuq belgisi uchun oddiy ' ishlat (o'yin, g'alaba).
- Klub nomlari o'zbekcha: Barselona, Liverpul, Manchester Siti, Manchester Yunayted, Chelsi, Tottenxem,
  Bavariya, Yuventus, Atletiko Madrid, PSJ, Marsel. Futbolchi va murabbiy ismlarini manbadagi asl lotin
  yozilishida qoldir, faqat maxsus harflarni oddiysiga almashtir (Richarlison, Mbappe, Haaland, Bellingham).
- Faqat berilgan ma'lumotga tayan. O'zingdan fakt, raqam, sana, sabab yoki gap qo'shma, hatto to'g'ri
  deb o'ylasang ham. Matnda nima bo'lsa, faqat shuni qayta yoz.
- Pul birligini aynan saqla: £ = funt sterling, € = yevro, $ = dollar. Hech qachon almashtirma.
- Jonli, qisqa va tushunarli yoz, sariq gazeta uslubisiz.
- Telegram HTML: faqat <b> va <i> teglaridan foydalan. Boshqa teg ishlatma."""


def gemini(soz, json_kerak=True):
    if not S.GEMINI_KEY:
        return None
    tana = {
        "systemInstruction": {"parts": [{"text": USLUB}]},
        "contents": [{"role": "user", "parts": [{"text": soz}]}],
        "generationConfig": {"temperature": 0.6},
    }
    if json_kerak:
        tana["generationConfig"]["responseMimeType"] = "application/json"
    for model in S.GEMINI_MODELLAR:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for urinish in range(3):
            try:
                so = urllib.request.Request(url, data=json.dumps(tana).encode(), headers={
                    "Content-Type": "application/json", "x-goog-api-key": S.GEMINI_KEY})
                with urllib.request.urlopen(so, timeout=150) as r:
                    d = json.loads(r.read())
                matn = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
                return json.loads(matn) if json_kerak else matn.strip()
            except urllib.error.HTTPError as e:
                xato = e.read().decode(errors="ignore")[:300]
                print(f"Gemini {model} xato {e.code}: {xato}")
                if e.code in (429, 500, 503):
                    time.sleep(20 * (urinish + 1))
                    continue
                break  # 404 va boshqalar: keyingi modelga o'tamiz
            except Exception as e:
                print(f"Gemini {model} javobi tushunilmadi:", e)
                time.sleep(5)
    return None


def yangiliklarni_tayyorla(elementlar, oldingi_sarlavhalar):
    """Har bir yangilikka ball qo'yadi va o'zbekcha post yozadi."""
    royxat = "\n\n".join(
        f"[{i}] Manba: {e['manba']}\nSarlavha: {e['sarlavha']}\nMatn: {e['matn']}"
        for i, e in enumerate(elementlar))
    oldingi = "\n".join(f"- {s}" for s in oldingi_sarlavhalar[-30:]) or "(hali yo'q)"
    soz = f"""Quyida ingliz tilidagi futbol yangiliklari berilgan.
Har biriga 0 dan 10 gacha "ball" qo'y: O'zbekistondagi top-5 chempionat muxlislari uchun qanchalik qiziq va muhim.
- 9-10: katta klubning yirik transferi rasmiy tasdiqlandi, murabbiy ishdan ketdi, yulduzning og'ir jarohati, katta janjal.
- 6-8: katta klublar va yulduzlar haqida muhim xabar, transfer mish-mishi ishonchli manbadan, mashhur odamning qiziq gapi.
- 0-3: top-5 chempionatga aloqasi yo'q (quyi ligalar, ayollar futboli, boshqa mamlakatlar, boshqa sport),
  jonli matn sahifalari, "qanday tomosha qilish", viktorina, podkast, kichik klublarning mayda xabarlari.
- Agar xabar quyidagi allaqachon joylangan xabarlardan biri bilan bir xil voqea bo'lsa, ball 0.
- Agar ro'yxatdagi ikki xabar bir voqea haqida bo'lsa, faqat batafsilrog'iga ball qo'y, ikkinchisiga 0.

Allaqachon joylangan xabarlar:
{oldingi}

"tur": "transfer", "jarohat", "fikr" (murabbiy, futbolchi, ekspert yoki mashhur odamning gapi), "yangilik".

Ball 6 va undan yuqori bo'lsa "post" yoz:
- 1-qator: mos emoji + <b>qisqa, kuchli sarlavha</b>
- bo'sh qator, keyin 2-4 gapda mazmuni. "fikr" turida gapni qo'shtirnoqda keltir va kim aytganini yoz.
- oxirida bo'sh qator va 2-3 ta heshteg (#transfer #RealMadrid kabi, heshtegda probel va tutuq belgisi bo'lmasin).
- jami 650 belgidan oshmasin.

Faqat JSON qaytar: [{{"i": 0, "ball": 7, "tur": "transfer", "post": "..."}}, ...]
Yangiliklar:

{royxat}"""
    javob = gemini(soz)
    if not isinstance(javob, list):
        return None
    return javob


def taqqoslash(malumot_json, afsona, hozirgi):
    soz = f"""Afsona futbolchi va hozirgi yulduzni taqqoslovchi qisqa post yoz (rasm ostiga).
Ma'lumot (Vikipediya kartochkasidan, faqat chempionat o'yinlari):
{malumot_json}

Qoidalar:
- Faqat shu ma'lumotdagi raqam va faktlarni ishlat. Kubok, sovrin, Oltin to'p yoki boshqa
  narsalarni tilga olma, chunki ular ma'lumotda yo'q.
- Hozirgi futbolchi karyerasi davom etayotganini va yoshini hisobga olib, adolatli taqqosla.
- Tuzilishi: 1-qator ⚖️ <b>{afsona} vs {hozirgi}</b>, bo'sh qator, 3-4 gap, oxirida
  "Sizningcha, kim zo'rroq? Ovoz bering 👇".
- Jami 600 belgidan oshmasin. Faqat post matnini qaytar."""
    return gemini(soz, json_kerak=False)


def prevyu(oyin, jadval_uy, jadval_meh, liga_nomi, vaqt):
    u, m = oyin["uy"], oyin["mehmon"]

    def tavsif(j, jd):
        s = f"{j['nom']}: mavsumdagi natijasi (yutuq-durang-mag'lubiyat) {j['rekord'] or 'nomalum'}"
        if j["forma"]:
            s += f", oxirgi o'yinlar (W yutuq, D durang, L mag'lubiyat, eskisidan yangisiga) {j['forma']}"
        if jd:
            s += f", jadvalda {jd.get('orin')}-o'rin, {jd.get('ochko')} ochko, {jd.get('oyin')} o'yin"
        return s

    soz = f"""Shu o'yin uchun o'yin oldi prevyu posti yoz (rasm ostiga yoziladi).
Chempionat: {liga_nomi}
O'yin: {u['nom']} (uyda) - {m['nom']} (mehmonda)
Boshlanish: {vaqt} (Toshkent vaqti)
Stadion: {oyin['stadion'] or 'nomalum'}
{tavsif(u, jadval_uy)}
{tavsif(m, jadval_meh)}

Tuzilishi:
- 1-qator: 🔥 <b>{u['nom']} — {m['nom']}</b>
- 2-qator: 🏆 chempionat · ⏰ vaqt
- bo'sh qator, so'ng 3-4 gapda: jamoalarning holati, jadvaldagi o'rni, bu o'yin nimasi bilan muhim.
  Faqat yuqoridagi raqamlarga tayan, tarkib yoki jarohatlar haqida o'ylab topma.
- oxirida: "Sizningcha, kim yutadi? 👇"
Jami 700 belgidan oshmasin. Faqat post matnini qaytar, JSON emas."""
    return gemini(soz, json_kerak=False)
