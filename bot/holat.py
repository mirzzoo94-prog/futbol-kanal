"""Bot nimalarni joylaganini eslab qoladi (data/holat.json)."""
import json
import os
import subprocess
import time

from . import sozlamalar as S

PAPKA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
FAYL = os.path.join(PAPKA, "sinov_holat.json" if S.SINOV else "holat.json")


def yukla():
    h = {}
    if os.path.exists(FAYL):
        with open(FAYL, encoding="utf-8") as f:
            h = json.load(f)
    h.setdefault("korilgan", {})   # yangilik havolasi -> vaqt
    h.setdefault("navbat", [])     # joylanishini kutayotgan yangiliklar
    h.setdefault("belgilar", {})   # "gol:..", "natija:..", "prevyu:.." -> vaqt
    h.setdefault("kun", {})        # sana -> {"yangilik": soni}
    h.setdefault("oxirgi_yangilik", 0)
    h.setdefault("joylangan_sarlavhalar", [])
    return h


def tozala(h):
    eski = time.time() - 10 * 86400
    for k in ("korilgan", "belgilar"):
        h[k] = {a: v for a, v in h[k].items() if v > eski}
    h["kun"] = dict(sorted(h["kun"].items())[-5:])
    h["joylangan_sarlavhalar"] = h["joylangan_sarlavhalar"][-40:]


def saqla(h):
    tozala(h)
    os.makedirs(PAPKA, exist_ok=True)
    vaqtincha = FAYL + ".tmp"
    with open(vaqtincha, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, indent=1)
    os.replace(vaqtincha, FAYL)


def github_push():
    """GitHub'da ishlayotganda holatni omborga yozib qo'yadi (keyingi ishga tushish uchun)."""
    if not os.environ.get("GITHUB_ACTIONS") or S.SINOV:
        return
    try:
        subprocess.run(["git", "add", "data/holat.json"], check=True)
        if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
            return
        subprocess.run(["git", "commit", "-q", "-m", "holat"], check=True)
        subprocess.run(["git", "pull", "-q", "--rebase"], check=False)
        subprocess.run(["git", "push", "-q"], check=True)
    except Exception as e:
        print("git push bo'lmadi:", e)
