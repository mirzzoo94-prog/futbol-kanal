"""Kanalga post, rasm va so'rovnoma yuborish."""
import html
import json
import os
import re
import time
import urllib.error
import urllib.request
import uuid

from . import sozlamalar as S

SINOV_PAPKA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sinov")
_sanoq = [0]


def _so_rov(usul, maydonlar, fayl=None):
    url = f"https://api.telegram.org/bot{S.TOKEN}/{usul}"
    if fayl:
        chegara = uuid.uuid4().hex
        qismlar = []
        for k, v in maydonlar.items():
            qismlar.append(f'--{chegara}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        nom, malumot = fayl
        qismlar.append(f'--{chegara}\r\nContent-Disposition: form-data; name="photo"; filename="{nom}"\r\n'
                       f'Content-Type: image/png\r\n\r\n'.encode() + malumot + b"\r\n")
        qismlar.append(f"--{chegara}--\r\n".encode())
        tana, tur = b"".join(qismlar), f"multipart/form-data; boundary={chegara}"
    else:
        tana, tur = json.dumps(maydonlar).encode(), "application/json"
    for urinish in range(4):
        try:
            so = urllib.request.Request(url, data=tana, headers={"Content-Type": tur})
            with urllib.request.urlopen(so, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            d = json.loads(e.read() or b"{}")
            if e.code == 429:
                time.sleep(d.get("parameters", {}).get("retry_after", 10) + 1)
                continue
            raise RuntimeError(f"Telegram {usul}: {d.get('description')}")
        except urllib.error.URLError:
            time.sleep(5)
    raise RuntimeError(f"Telegram {usul}: javob yo'q")


def _imzo(matn):
    matn = matn.rstrip()
    return f"{matn}\n\n👉 {S.KANAL_IMZO}" if S.KANAL_IMZO else matn


def _oddiy(matn):
    """HTML buzuq bo'lsa, teglarsiz variant."""
    return html.escape(html.unescape(re.sub(r"<[^>]+>", "", matn)))


def _sinov(tur, matn, rasm=None):
    _sanoq[0] += 1
    print(f"\n===== [{tur}] =====\n{matn}")
    if rasm:
        os.makedirs(SINOV_PAPKA, exist_ok=True)
        yol = os.path.join(SINOV_PAPKA, f"{_sanoq[0]:02d}.png")
        with open(yol, "wb") as f:
            f.write(rasm)
        print(f"(rasm: {yol})")


def xabar(matn, havola=None):
    matn = _imzo(matn)
    if S.SINOV:
        return _sinov("XABAR", matn + (f"\n(havola oldindan ko'rinishi: {havola})" if havola else ""))
    m = {"chat_id": S.KANAL, "text": matn, "parse_mode": "HTML"}
    m["link_preview_options"] = ({"url": havola, "prefer_large_media": True, "show_above_text": False}
                                 if havola else {"is_disabled": True})
    try:
        return _so_rov("sendMessage", m)
    except RuntimeError as e:
        if "parse" not in str(e).lower():
            raise
        m["text"] = _oddiy(matn)
        return _so_rov("sendMessage", m)


def rasm(png, izoh):
    izoh = _imzo(izoh)
    if len(izoh) > 1024:
        izoh = izoh[:1000].rsplit("\n", 1)[0]
    if S.SINOV:
        return _sinov("RASM", izoh, png)
    m = {"chat_id": S.KANAL, "caption": izoh, "parse_mode": "HTML"}
    try:
        return _so_rov("sendPhoto", m, ("afisha.png", png))
    except RuntimeError as e:
        if "parse" not in str(e).lower():
            raise
        m["caption"] = _oddiy(izoh)
        return _so_rov("sendPhoto", m, ("afisha.png", png))


def viktorina(savol, variantlar, togri, izoh):
    """Telegram viktorinasi: to'g'ri javob belgilangan, javobdan keyin izoh ko'rinadi."""
    if S.SINOV:
        return _sinov("VIKTORINA", savol + "\n" + "\n".join(
            f"  {'✔' if i == togri else '○'} {v}" for i, v in enumerate(variantlar)) + f"\n  izoh: {izoh}")
    return _so_rov("sendPoll", {"chat_id": S.KANAL, "question": savol[:300],
                                "options": [{"text": v[:100]} for v in variantlar],
                                "type": "quiz", "correct_option_id": togri,
                                "explanation": izoh[:200], "is_anonymous": True})


def sorovnoma(savol, variantlar):
    if S.SINOV:
        return _sinov("SO'ROVNOMA", savol + "\n" + "\n".join(f"  ○ {v}" for v in variantlar))
    return _so_rov("sendPoll", {"chat_id": S.KANAL, "question": savol,
                                "options": [{"text": v} for v in variantlar], "is_anonymous": True})
