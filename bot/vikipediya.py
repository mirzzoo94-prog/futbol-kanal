"""Vikipediyadagi futbolchi kartochkasi (infobox): klublar, yillar, o'yinlar, gollar."""
import json
import re
import urllib.parse
import urllib.request

UA = {"User-Agent": "FutbolKanalBot/1.0 (https://github.com/mirzzoo94-prog/futbol-kanal)"}


def _wikitext(sarlavha):
    q = urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content",
                                "rvsection": 0, "titles": sarlavha, "redirects": 1,
                                "format": "json", "formatversion": 2})
    so = urllib.request.Request("https://en.wikipedia.org/w/api.php?" + q, headers=UA)
    d = json.loads(urllib.request.urlopen(so, timeout=30).read())
    sahifa = d["query"]["pages"][0]
    if sahifa.get("missing"):
        return ""
    return sahifa["revisions"][0]["content"]


def _toza(t):
    t = re.sub(r"<ref[^>]*/>", "", t)
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"\{\{\s*(?:nowrap|nobr)\s*\|([^{}]*)\}\}", r"\1", t, flags=re.I)
    for _ in range(3):
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("&nbsp;", " ").replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", t).strip()


def _son(t):
    m = re.search(r"\d+", t or "")
    return int(m.group()) if m else None


def _maydonlar(matn):
    """Infobox ichini yuqori darajadagi '|' belgilari bo'yicha bo'ladi ([[..]] va {{..}} ichidagilarini emas)."""
    bosh = matn.lower().find("{{infobox football biography")
    i, chuqurlik, qismlar, joriy = bosh + 2, 1, [], []
    while i < len(matn) and chuqurlik > 0:
        ikki = matn[i:i + 2]
        if ikki in ("{{", "[["):
            chuqurlik += 1
            joriy.append(ikki)
            i += 2
            continue
        if ikki in ("}}", "]]"):
            chuqurlik -= 1
            if chuqurlik == 0:
                break
            joriy.append(ikki)
            i += 2
            continue
        if matn[i] == "|" and chuqurlik == 1:
            qismlar.append("".join(joriy))
            joriy = []
        else:
            joriy.append(matn[i])
        i += 1
    qismlar.append("".join(joriy))
    maydon = {}
    for q in qismlar:
        if "=" in q:
            k, v = q.split("=", 1)
            maydon[k.strip().lower()] = v.strip()
    return maydon


def kartochka(sarlavha):
    """-> {"ism", "tugilgan", "klublar": [{yillar, klub, ijara, oyin, gol}], "terma": {...}, "jami_*"} yoki None"""
    matn = _wikitext(sarlavha)
    if "infobox football biography" not in matn.lower():
        return None
    maydon = _maydonlar(matn)
    klublar = []
    for i in range(1, 40):
        klub = maydon.get(f"clubs{i}")
        if klub is None:
            break
        nom = _toza(klub)
        ijara = "→" in nom or "loan" in nom.lower()
        nom = re.sub(r"\(loan\)|→", "", nom).strip()
        if re.search(r"\b(II|B|C|U-?\d\d|Reserves|Castilla|Atlètic|Youth|Primavera|Academy)\s*$", nom):
            continue  # zaxira va yoshlar jamoalari hisobga olinmaydi
        klublar.append({"yillar": _toza(maydon.get(f"years{i}", "")), "klub": nom, "ijara": ijara,
                        "oyin": _son(_toza(maydon.get(f"caps{i}", ""))),
                        "gol": _son(_toza(maydon.get(f"goals{i}", "")))})
    def ol(nom, i):  # "nationalteam1" va "national_team1" ikkalasi ham uchraydi
        return maydon.get(f"national{nom}{i}", maydon.get(f"national_{nom}{i}"))

    terma = []
    for i in range(1, 15):
        jamoa = ol("team", i)
        if jamoa is None:
            break
        terma.append({"yillar": _toza(ol("years", i) or ""), "jamoa": _toza(jamoa),
                      "oyin": _son(_toza(ol("caps", i) or "")), "gol": _son(_toza(ol("goals", i) or ""))})
    katta_terma = [t for t in terma if not re.search(r"U-?\d\d|under|olympic|\bB\b", t["jamoa"], re.I)]
    tug = re.search(r"\|\s*(1[89]\d\d|20\d\d)\s*\|", maydon.get("birth_date", ""))
    return {
        "ism": _toza(maydon.get("name", sarlavha)) or sarlavha,
        "tugilgan": int(tug.group(1)) if tug else None,
        "pozitsiya": _toza(maydon.get("position", "")),
        "klublar": klublar,
        "terma": katta_terma[-1] if katta_terma else None,
        "jami_oyin": sum(k["oyin"] or 0 for k in klublar),
        "jami_gol": sum(k["gol"] or 0 for k in klublar),
        "manba": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(sarlavha.replace(" ", "_")),
    }
