"""تصنيف كل وظيفة: هل هي في غزة؟ Remote مفتوحة لنا؟ برمجة أم مؤسسات؟"""
from __future__ import annotations

import re

from . import config
from .sources import Job


def _has(text: str, words) -> bool:
    return any(w in text for w in words)


def _has_word(text: str, words) -> bool:
    """مطابقة كلمة كاملة للكلمات الإنجليزية (حتى لا تطابق gis كلمة logistics)."""
    for w in words:
        w = w.strip()
        if re.search(r"[a-z]", w):
            if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", text):
                return True
        elif w in text:
            return True
    return False


OTHER_PLACES = ["jerusalem", "west bank", "ramallah", "nablus", "hebron", "bethlehem", "jenin",
                "القدس", "الضفة", "رام الله", "نابلس", "الخليل", "بيت لحم", "جنين"]
GAZA_DUTY = re.compile(r"(duty station|location|based in|work location|مكان العمل)[^.]{0,60}(gaza|غزة)", re.I)
TITLE_REGIONS = ["worldwide", "anywhere", "emea", "mena", "middle east", "africa"]


def _orgs_from_file(path="orgs.txt") -> list[str]:
    try:
        with open(path, encoding="utf-8") as f:
            return [l.strip().lower() for l in f if l.strip() and not l.startswith("#")]
    except FileNotFoundError:
        return []


MY_ORGS = _orgs_from_file()


def is_gaza(j: Job) -> bool:
    if j.trusted_gaza or j.source.startswith(("Facebook", "FB - ")):
        return True
    head = f"{j.title} {j.location}".lower()
    if _has(head, config.GAZA_WORDS):
        return True
    if _has(head, OTHER_PLACES):
        return False                     # مكان العمل مذكور وهو ليس غزة
    # ReliefWeb/UNjobs: نقبلها فقط إذا كان مكان العمل في الوصف غزة
    return j.hint == "gaza" and bool(GAZA_DUTY.search(j.snippet[:2500]))


def is_remote(j: Job) -> bool:
    if j.remote:
        return True
    return _has(f"{j.title} {j.location}".lower(), config.REMOTE_WORDS) or (
        j.hint == "remote" and _has(j.snippet[:1500].lower(), config.REMOTE_WORDS))


def remote_eligible(j: Job) -> bool:
    """Remote ومفتوحة لشخص في غزة (Worldwide / EMEA / MENA / Africa ...)."""
    full = f"{j.title} {j.location} {j.snippet}".lower()
    if _has(full, config.REMOTE_BLOCK_PHRASES):
        return False
    loc = re.sub(r"[^a-z؀-ۿ ,/|&-]", " ", j.location.lower())
    generic = {"", "remote", "anywhere", "worldwide", "remote job", "fully remote", "100 remote",
               "home based", "home-based", "remote first", "distributed"}
    tokens = [t.strip() for t in re.split(r"[,/|]| - ", loc)]
    if all(t in generic for t in tokens) or _has(loc, config.REMOTE_OK_REGIONS):
        return True
    loc = loc.strip(" ,-/|")
    # موقع محدد بدولة/مدينة بدون إشارة لمنطقتنا → نرفض
    if loc:
        return _has_word(j.title.lower(), TITLE_REGIONS)
    return _has(full[:2000], config.REMOTE_OK_REGIONS)


def category(j: Job) -> str:
    t = j.title.lower()
    if _has_word(t, config.IT_WORDS):
        return "it"
    return "ngo" if _has_word(t, config.NGO_WORDS) else "other"


def is_my_org(j: Job) -> bool:
    o = f"{j.org} {j.title}".lower()
    return any(len(x) > 3 and x in o for x in MY_ORGS)


def classify(j: Job) -> dict | None:
    """يرجع بيانات الوظيفة مع التصنيف، أو None إذا لا تناسب."""
    if j.source == "__meta__" or not j.title or not j.url:
        return None
    cat = category(j)
    if is_gaza(j):
        where = "gaza"                     # كل وظائف غزة بدون فلترة
    elif is_remote(j) and remote_eligible(j):
        if not (cat in ("it", "ngo") or j.target):
            return None
        where = "remote"
    else:
        return None
    d = j.to_dict()
    d.update(where=where, cat=cat, my_org=is_my_org(j), snippet=j.snippet[:300])
    return d


def dedupe(items: list[dict]) -> list[dict]:
    out, keys = [], set()
    for d in items:
        k = (re.sub(r"\W+", "", d["title"].lower())[:60], re.sub(r"\W+", "", d["org"].lower())[:30])
        if d["id"] in keys or k in keys:
            continue
        keys.update({d["id"], k})
        out.append(d)
    return out
