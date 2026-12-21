"""Botning barcha sozlamalari bir joyda."""
import os
from datetime import timezone, timedelta

TZ = timezone(timedelta(hours=5))  # Toshkent vaqti

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
KANAL = os.environ.get("CHANNEL_ID", "").strip()          # masalan: @futbol_kanal
KANAL_IMZO = os.environ.get("KANAL_IMZO", KANAL).strip()  # post oxiridagi imzo
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODELLAR = [m.strip() for m in os.environ.get(
    "GEMINI_MODEL", "gemini-3.5-flash-lite,gemini-3.5-flash,gemini-flash-lite-latest").split(",") if m.strip()]

# Token bo'lmasa yoki DRY_RUN=1 bo'lsa, hech narsa yuborilmaydi: postlar ekranga chiqadi
SINOV = os.environ.get("DRY_RUN") == "1" or not TOKEN or not KANAL

ENG = "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"
LIGALAR = {
    "eng.1": {"nom": "Angliya Premyer-ligasi", "qisqa": "APL", "bayroq": ENG, "teg": "#APL",
              "youtube": "https://www.youtube.com/@premierleague"},
    "esp.1": {"nom": "Ispaniya La Ligasi", "qisqa": "La Liga", "bayroq": "\U0001F1EA\U0001F1F8", "teg": "#LaLiga",
              "youtube": "https://www.youtube.com/@LaLiga"},
    "ita.1": {"nom": "Italiya Seriya A", "qisqa": "Seriya A", "bayroq": "\U0001F1EE\U0001F1F9", "teg": "#SeriyaA",
              "youtube": "https://www.youtube.com/@seriea"},
    "ger.1": {"nom": "Germaniya Bundesligasi", "qisqa": "Bundesliga", "bayroq": "\U0001F1E9\U0001F1EA", "teg": "#Bundesliga",
              "youtube": "https://www.youtube.com/@bundesliga"},
    "fra.1": {"nom": "Fransiya Liga 1", "qisqa": "Liga 1", "bayroq": "\U0001F1EB\U0001F1F7", "teg": "#Liga1",
              "youtube": "https://www.youtube.com/@Ligue1"},
}

# Katta jamoalar (ESPN raqami: o'zbekcha nomi). Shular o'ynagan o'yinlarda
# afisha, prevyu, so'rovnoma, har bir gol va natija alohida post bo'ladi.
KATTA = {
    "359": "Arsenal", "363": "Chelsi", "364": "Liverpul", "382": "Manchester Siti",
    "360": "Manchester Yunayted", "367": "Tottenxem", "361": "Nyukasl",
    "86": "Real Madrid", "83": "Barselona", "1068": "Atletiko Madrid",
    "110": "Inter", "103": "Milan", "111": "Yuventus", "114": "Napoli", "104": "Roma",
    "132": "Bavariya", "124": "Borussiya Dortmund", "131": "Bayer Leverkuzen",
    "160": "PSJ", "176": "Marsel", "174": "Monako",
}
# Boshqa jamoalarning o'zbekcha yozilishi (bo'lmasa inglizcha nomi qoladi)
NOMLAR = {
    **KATTA,
    "362": "Aston Villa", "368": "Everton", "370": "Fulxem", "393": "Nottingem Forest",
    "331": "Brayton", "384": "Kristal Pelas", "349": "Bornmut", "337": "Brentford",
    "357": "Lids Yunayted", "366": "Sanderlend", "373": "Ipsvich",
    "243": "Sevilya", "244": "Real Betis", "94": "Valensiya", "102": "Vilyarreal",
    "93": "Atletik Bilbao", "89": "Real Sosyedad",
    "105": "Atalanta", "112": "Latsio", "109": "Fiorentina", "239": "Torino", "107": "Bolonya",
    "11420": "RB Leyptsig", "134": "Shtutgart", "125": "Ayntraxt Frankfurt",
    "268": "Borussiya Myonxengladbax", "133": "Shalke 04", "137": "Verder Bremen",
    "167": "Lion", "166": "Lill", "2502": "Nitssa", "175": "Lans", "169": "Renn",
}

YANGILIK_KUNIGA = 14         # kuniga eng ko'p yangilik posti
YANGILIK_ORALIQ = 35 * 60    # ikki yangilik orasidagi eng kam vaqt (soniya)
SHOSHILINCH_ORALIQ = 12 * 60 # juda muhim yangilik (ball 9-10) uchun
YANGILIK_MIN_BALL = 5        # 0-10 dan; shundan pastini joylamaydi
TUN = (1, 8)                 # 01:00-08:00 da yangilik joylanmaydi (gollar joylanadi)
ERTALAB = (8, 30)            # ertalabki natijalar va bugungi o'yinlar shu vaqtdan keyin
PREVYU_OLDIN = 3 * 3600      # katta o'yindan necha soniya oldin prevyu chiqadi
JONLI_MAX = 5 * 3600 + 15 * 60  # bitta ishga tushishda eng ko'p kuzatish vaqti

RSS = [
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("Sky Sports", "https://www.skysports.com/rss/11095"),
    ("The Guardian", "https://www.theguardian.com/football/rss"),
    ("ESPN", "https://www.espn.com/espn/rss/soccer/news"),
]
