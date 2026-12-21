"""O'zbek futbolchilari postlarini sinash: o'tgan o'yinni 'hozir' bo'layotgandek ko'rsatadi.
Ishga tushirish: python sinov_uzlar.py [liga] [jamoa_id]   (standart: eng.1 382 = Manchester Siti)
"""
import json
import os
import sys
from datetime import datetime, timedelta

os.environ["DRY_RUN"] = "1"
from bot import main, manbalar, holat

liga = sys.argv[1] if len(sys.argv) > 1 else "eng.1"
jamoa = sys.argv[2] if len(sys.argv) > 2 else "382"
h = holat.yukla()
h["belgilar"] = {}
print("Qidirilmoqda...")
h["uzlar"] = manbalar.uz_futbolchilar()
print({p["ism"]: p["jamoa"] for p in h["uzlar"].values()})

jadval = json.loads(manbalar.olish(
    f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/teams/{jamoa}/schedule"))
oxirgi = [e for e in jadval["events"] if e["competitions"][0]["status"]["type"]["completed"]][-1]
sana = datetime.fromisoformat(oxirgi["date"].replace("Z", "+00:00")) - timedelta(hours=5)
o = next(x for x in manbalar.oyinlar([(liga, sana.strftime("%Y%m%d"))]) if x["id"] == oxirgi["id"])
print("O'yin:", o["uy"]["nom"], o["uy"]["hisob"], ":", o["mehmon"]["hisob"], o["mehmon"]["nom"])

main.hozir = lambda: o["boshlanish"] - timedelta(minutes=50)
main.uz_tarkib_qadami(h, dict(o, holat="pre", tugadi=False, gollar=[]))
main.hozir = lambda: o["boshlanish"] + timedelta(minutes=100)
main.uz_gollar_qadami(h, dict(o, holat="in", tugadi=False))
main.uz_natija_qadami(h, o)
main.hozir = lambda: o["boshlanish"].replace(hour=4, minute=0)
main.ertalab_qadami(h, [dict(o, holat="pre", tugadi=False)])
