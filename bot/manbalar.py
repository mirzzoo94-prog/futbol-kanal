"""Yangiliklar (RSS) va o'yinlar (ESPN) ni olish."""
import html
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from . import sozlamalar as S

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}


def olish(url, urinish=2):
    for i in range(urinish + 1):
        try:
            so = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(so, timeout=25) as r:
                return r.read()
        except Exception as e:
            if i == urinish:
                raise
            print("qayta urinish:", url, e)
            time.sleep(3)


def toza_matn(t):
    t = re.sub(r"<[^>]+>", " ", t or "")
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def havola_kaliti(link):
    return link.split("?")[0].split("#")[0].rstrip("/")


def yangiliklar():
    natija = []
    for manba, url in S.RSS:
        try:
            ildiz = ET.fromstring(olish(url))
        except Exception as e:
            print("RSS o'qilmadi:", manba, e)
            continue
        for item in ildiz.iter("item"):
            link = (item.findtext("link") or "").strip()
            sarlavha = toza_matn(item.findtext("title"))
            if not link or not sarlavha:
                continue
            try:
                sana = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone.utc)
            except Exception:
                sana = datetime.now(timezone.utc)
            natija.append({
                "manba": manba, "sarlavha": sarlavha, "link": link,
                "kalit": havola_kaliti(link),
                "matn": toza_matn(item.findtext("description"))[:700],
                "sana": sana,
            })
    return natija


# ---------------- O'yinlar ----------------

def _jamoa(c):
    t = c["team"]
    rek = (c.get("records") or [{}])[0].get("summary", "")
    return {
        "id": t["id"],
        "nom": S.NOMLAR.get(t["id"]) or S.ISM_NOMLAR.get(t.get("displayName", ""), t.get("displayName", "")),
        "asl_nom": t.get("displayName", ""),
        "logo": t.get("logo", ""),
        "hisob": int(c["score"]) if str(c.get("score", "")).isdigit() else 0,
        "forma": c.get("form", ""),
        "rekord": rek,  # yutuq-durang-mag'lubiyat
    }


def _oyin(liga, e):
    c = e["competitions"][0]
    holat = e["status"]["type"]
    uy = next(x for x in c["competitors"] if x.get("homeAway") == "home")
    meh = next(x for x in c["competitors"] if x.get("homeAway") == "away")
    gollar = []
    for d in c.get("details", []):
        if not d.get("scoringPlay") or d.get("shootout"):
            continue
        a = (d.get("athletesInvolved") or [{}])[0]
        gollar.append({
            "jamoa": (d.get("team") or {}).get("id"),
            "oyinchi": a.get("displayName", "?"),
            "oyinchi_id": str(a.get("id", "")),
            "daqiqa": (d.get("clock") or {}).get("displayValue", ""),
            "penalti": bool(d.get("penaltyKick")),
            "avtogol": bool(d.get("ownGoal")),
        })
    video = next((l["href"] for l in e.get("links", []) if "/video/" in l.get("href", "")), "")
    return {
        "id": e["id"], "liga": liga,
        "boshlanish": datetime.fromisoformat(e["date"].replace("Z", "+00:00")),
        "holat": holat.get("state"),            # pre / in / post
        "tugadi": bool(holat.get("completed")),
        "status": holat.get("name", ""),
        "soat": e["status"].get("displayClock", ""),
        "uy": _jamoa(uy), "mehmon": _jamoa(meh),
        "gollar": gollar, "video": video,
        "stadion": (c.get("venue") or {}).get("fullName", ""),
    }


def _jadval_olish(juft):
    liga, sana = juft
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard?dates={sana}"
    try:
        return liga, json.loads(olish(url)).get("events", [])
    except Exception as e:
        print("ESPN o'qilmadi:", liga, sana, e)
        return liga, []


def oyinlar(juftlar):
    """juftlar: [(liga, 'YYYYMMDD'), ...] -> o'yinlar ro'yxati (takrorsiz)."""
    topildi = {}
    with ThreadPoolExecutor(8) as ex:
        for liga, voqealar in ex.map(_jadval_olish, list(juftlar)):
            for e in voqealar:
                try:
                    topildi[e["id"]] = _oyin(liga, e)
                except Exception as x:
                    print("o'yin tushunilmadi:", e.get("id"), x)
    return list(topildi.values())


def hamma_oyinlar():
    bugun = datetime.now(timezone.utc).date()
    sanalar = [(bugun + timedelta(days=k)).strftime("%Y%m%d") for k in (-1, 0, 1)]
    return oyinlar([(l, s) for l in S.BARCHA_LIGALAR for s in sanalar])


def _uz_jamoa(arg):
    liga, tid, tnom = arg
    topildi = {}
    try:
        r = json.loads(olish(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/teams/{tid}/roster"))
        for a in r.get("athletes", []):
            if a.get("citizenship") == "Uzbekistan":
                topildi[str(a["id"])] = {"ism": S.UZ_ISMLAR.get(str(a["id"]), a.get("displayName", "")),
                                         "jamoa_id": str(tid),
                                         "jamoa": S.NOMLAR.get(str(tid)) or S.ISM_NOMLAR.get(tnom, tnom)}
    except Exception as e:
        print("tarkib o'qilmadi:", liga, tid, e)
    return topildi


def uz_futbolchilar():
    """Kuzatiladigan chempionatlardagi barcha O'zbekiston fuqarolari: id -> {ism, jamoa_id, jamoa}."""
    jamoalar = []
    for liga in S.UZ_SKAN_LIGALAR:
        try:
            t = json.loads(olish(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/teams"))
            jamoalar += [(liga, x["team"]["id"], x["team"]["displayName"])
                         for x in t["sports"][0]["leagues"][0]["teams"]]
        except Exception as e:
            print("jamoalar o'qilmadi:", liga, e)
    natija = {}
    with ThreadPoolExecutor(8) as ex:
        for d in ex.map(_uz_jamoa, jamoalar):
            natija.update(d)
    return natija


def tarkib(liga, oyin_id):
    """O'yin tarkibi: futbolchi id -> {asosiy, chiqdi, almashdi, gol, assist}. E'lon qilinmagan bo'lsa {}."""
    try:
        s = json.loads(olish(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/summary?event={oyin_id}"))
    except Exception as e:
        print("tarkib o'qilmadi:", oyin_id, e)
        return {}
    res = {}
    for t in s.get("rosters", []):
        for p in t.get("roster", []):
            st = {x.get("name"): x.get("value") for x in p.get("stats", [])}
            res[str(p["athlete"]["id"])] = {
                "asosiy": bool(p.get("starter")), "chiqdi": bool(p.get("subbedIn")),
                "almashdi": bool(p.get("subbedOut")),
                "gol": int(st.get("totalGoals") or 0), "assist": int(st.get("goalAssists") or 0),
            }
    return res


_jadval_kesh = {}


def jadval(liga):
    """jamoa id -> {"orin", "ochko", "oyin"}"""
    if liga in _jadval_kesh:
        return _jadval_kesh[liga]
    res = {}
    try:
        d = json.loads(olish(f"https://site.api.espn.com/apis/v2/sports/soccer/{liga}/standings"))
        for ent in d["children"][0]["standings"]["entries"]:
            st = {s["name"]: s.get("displayValue") for s in ent["stats"]}
            res[ent["team"]["id"]] = {"orin": st.get("rank"), "ochko": st.get("points"),
                                     "oyin": st.get("gamesPlayed")}
    except Exception as e:
        print("jadval o'qilmadi:", liga, e)
    _jadval_kesh[liga] = res
    return res
