"""
مصادر الوظائف. كل دالة ترجع قائمة Jobs، وأي خطأ يُسجَّل ولا يوقف البوت.
"""
from __future__ import annotations

import html
import json
import os
import random
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlencode, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from . import config

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
TIMEOUT = 25


@dataclass
class Job:
    title: str
    url: str
    source: str
    org: str = ""
    location: str = ""
    posted: str = ""
    snippet: str = ""
    hint: str | None = None          # gaza / remote
    remote: bool = False             # المصدر نفسه يقول إنها Remote
    trusted_gaza: bool = False       # المصدر مخصص لغزة (لا نحتاج كلمة "غزة")
    target: bool = False             # من الشركات المستهدفة ⭐
    tags: list = field(default_factory=list)

    @property
    def id(self) -> str:
        return canonical_url(self.url)

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["id"] = self.id
        return d


def canonical_url(url: str) -> str:
    p = urlparse(url.strip())
    # روابط LinkedIn: رقم الوظيفة هو المعرّف
    m = re.search(r"linkedin\.com/jobs/view/(?:[^/]*-)?(\d+)", url)
    if m:
        return f"linkedin:{m.group(1)}"
    query = "" if p.netloc.endswith(("linkedin.com", "unjobs.org", "devex.com", "idealist.org")) else p.query
    return urlunparse((p.scheme, p.netloc.lower(), p.path.rstrip("/"), "", query, ""))


def clean(text: str | None, limit: int = 4000) -> str:
    if not text:
        return ""
    if "<" in text:
        text = BeautifulSoup(html.unescape(text), "lxml").get_text(" ")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()[:limit]


class Http:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9,ar;q=0.8"})

    def get(self, url, **kw):
        last = None
        for attempt in range(2):
            try:
                r = self.s.get(url, timeout=TIMEOUT, **kw)
                if r.status_code in (429, 999) and attempt == 0:
                    time.sleep(8)
                    continue
                r.raise_for_status()
                return r
            except requests.RequestException as e:
                last = e
                time.sleep(2)
        raise last

    def post_json(self, url, payload):
        r = self.s.post(url, json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()


# ============================================================== ReliefWeb (API رسمي)
def reliefweb(http: Http) -> list[Job]:
    appname = os.environ.get("RELIEFWEB_APPNAME", "").strip()
    if not appname:
        raise RuntimeError("RELIEFWEB_APPNAME غير مضبوط (سجّل اسم تطبيق مجاني من ReliefWeb)")
    url = f"https://api.reliefweb.int/v2/jobs?appname={appname}"
    fields = ["title", "url_alias", "url", "source.name", "city.name", "country.name",
              "date.created", "date.closing", "body"]
    queries = [
        ("gaza", {"filter": {"field": "country.iso3", "value": "pse"}}),
        ("remote", {"query": {"value": '"home-based" OR "home based" OR remote', "fields": ["title", "body"]}}),
    ]
    jobs = []
    for hint, q in queries:
        payload = {"limit": 200, "sort": ["date.created:desc"], "fields": {"include": fields}, **q}
        for item in http.post_json(url, payload).get("data", []):
            f = item.get("fields", {})
            cities = ", ".join(c.get("name", "") for c in f.get("city", []) or [])
            countries = ", ".join(c.get("name", "") for c in f.get("country", []) or [])
            jobs.append(Job(
                title=f.get("title", ""),
                url=f.get("url_alias") or f.get("url") or f"https://reliefweb.int/job/{item.get('id')}",
                source="ReliefWeb",
                org=", ".join(s.get("name", "") for s in f.get("source", []) or []),
                location=", ".join(x for x in (cities, countries) if x),
                posted=(f.get("date") or {}).get("created", "")[:10],
                snippet=clean(f.get("body")),
                hint=hint,
            ))
    return jobs


# ============================================================== LinkedIn (بحث عام بدون تسجيل)
LI_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"


def parse_linkedin(html_text: str, hint: str | None) -> list[Job]:
    soup = BeautifulSoup(html_text, "lxml")
    out = []
    for card in soup.select("li"):
        a = card.select_one("a.base-card__full-link, a[href*='/jobs/view/']")
        t = card.select_one(".base-search-card__title, h3")
        if not a or not t:
            continue
        org = card.select_one(".base-search-card__subtitle, h4")
        loc = card.select_one(".job-search-card__location")
        tm = card.select_one("time")
        out.append(Job(
            title=clean(t.get_text()),
            url=a["href"].split("?")[0],
            source="LinkedIn",
            org=clean(org.get_text()) if org else "",
            location=clean(loc.get_text()) if loc else "",
            posted=tm.get("datetime", "") if tm else "",
            hint=hint,
        ))
    return out


def linkedin(http: Http) -> list[Job]:
    jobs, errors = [], 0
    searches = [(dict(s), "gaza") for s in config.LINKEDIN_GAZA_SEARCHES]
    for loc in config.LINKEDIN_REMOTE_LOCATIONS:
        for kw in config.LINKEDIN_REMOTE_KEYWORDS:
            searches.append(({"keywords": kw, "location": loc, "f_WT": "2"}, "remote"))
    for params, hint in searches:
        params = {**params, "f_TPR": "r86400", "start": 0}   # آخر 24 ساعة
        try:
            r = http.get(f"{LI_URL}?{urlencode(params)}")
            found = parse_linkedin(r.text, hint)
            for j in found:
                j.remote = hint == "remote"
            jobs += found
        except Exception:
            errors += 1
        time.sleep(random.uniform(2.5, 5))
    if errors == len(searches):
        raise RuntimeError("LinkedIn رفض كل الطلبات (غالباً حظر مؤقت لعنوان GitHub)")
    return jobs


# ============================================================== لوحات Remote (APIs رسمية)
def remoteok(http: Http) -> list[Job]:
    data = http.get("https://remoteok.com/api").json()
    return [Job(title=d.get("position", ""), url=d.get("url", ""), source="RemoteOK",
                org=d.get("company", ""), location=d.get("location", "") or "Remote",
                posted=(d.get("date") or "")[:10], snippet=clean(d.get("description"), 2500),
                hint="remote", remote=True, tags=d.get("tags", []))
            for d in data if isinstance(d, dict) and d.get("position")]


def remotive(http: Http) -> list[Job]:
    jobs = []
    for cat in ("software-dev", "data", "devops", "customer-support"):
        data = http.get(f"https://remotive.com/api/remote-jobs?category={cat}&limit=100").json()
        for d in data.get("jobs", []):
            jobs.append(Job(title=d.get("title", ""), url=d.get("url", ""), source="Remotive",
                            org=d.get("company_name", ""), location=d.get("candidate_required_location", ""),
                            posted=(d.get("publication_date") or "")[:10],
                            snippet=clean(d.get("description"), 2500), hint="remote", remote=True))
    return jobs


def jobicy(http: Http) -> list[Job]:
    jobs = []
    for geo in ("", "emea", "anywhere"):
        q = "count=100" + (f"&geo={geo}" if geo else "")
        try:
            data = http.get(f"https://jobicy.com/api/v2/remote-jobs?{q}").json()
        except Exception:
            continue
        for d in data.get("jobs", []):
            jobs.append(Job(title=clean(d.get("jobTitle")), url=d.get("url", ""), source="Jobicy",
                            org=d.get("companyName", ""), location=d.get("jobGeo", ""),
                            posted=(d.get("pubDate") or "")[:10], snippet=clean(d.get("jobExcerpt")),
                            hint="remote", remote=True))
    if not jobs:
        raise RuntimeError("Jobicy لم يرجع نتائج")
    return jobs


def workingnomads(http: Http) -> list[Job]:
    data = http.get("https://www.workingnomads.com/api/exposed_jobs/").json()
    return [Job(title=d.get("title", ""), url=d.get("url", ""), source="Working Nomads",
                org=d.get("company_name", ""), location=d.get("location", ""),
                posted=(d.get("pub_date") or "")[:10], snippet=clean(d.get("description"), 2500),
                hint="remote", remote=True)
            for d in data if isinstance(d, dict)]


# ============================================================== الشركات المستهدفة ⭐ (ATS)
def _greenhouse(http, slug):
    d = http.get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true").json()
    return [dict(title=j["title"], url=j["absolute_url"], location=(j.get("location") or {}).get("name", ""),
                 posted=(j.get("updated_at") or "")[:10], snippet=clean(j.get("content"), 3000))
            for j in d.get("jobs", [])]


def _lever(http, slug):
    d = http.get(f"https://api.lever.co/v0/postings/{slug}?mode=json").json()
    if not isinstance(d, list):
        return []
    return [dict(title=j["text"], url=j["hostedUrl"],
                 location=" / ".join(filter(None, [(j.get("categories") or {}).get("location", ""),
                                                   j.get("workplaceType", "")])),
                 posted="", snippet=clean(j.get("descriptionPlain"), 3000)) for j in d]


def _ashby(http, slug):
    d = http.get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}").json()
    out = []
    for j in d.get("jobs", []):
        locs = [j.get("location", "")] + [s.get("location", "") for s in j.get("secondaryLocations", []) or []]
        if j.get("isRemote"):
            locs.append("Remote")
        out.append(dict(title=j["title"], url=j.get("jobUrl", ""), location=", ".join(filter(None, locs)),
                        posted=(j.get("publishedAt") or "")[:10], snippet=clean(j.get("descriptionPlain"), 3000)))
    return out


def _workable(http, slug):
    d = http.get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}").json()
    return [dict(title=j["title"], url=j.get("url") or f"https://apply.workable.com/{slug}/j/{j.get('shortcode')}/",
                 location=", ".join(filter(None, [j.get("city", ""), j.get("country", ""),
                                                  "Remote" if j.get("telecommuting") else ""])),
                 posted=(j.get("published_on") or "")[:10], snippet="") for j in d.get("jobs", [])]


def _recruitee(http, slug):
    d = http.get(f"https://{slug}.recruitee.com/api/offers/").json()
    return [dict(title=j["title"], url=j.get("careers_url", ""),
                 location=", ".join(filter(None, [j.get("location", ""), "Remote" if j.get("remote") else ""])),
                 posted=(j.get("created_at") or "")[:10], snippet=clean(j.get("description"), 3000))
            for j in d.get("offers", [])]


ATS = [("Greenhouse", _greenhouse), ("Ashby", _ashby), ("Lever", _lever),
       ("Workable", _workable), ("Recruitee", _recruitee)]


def target_companies(http: Http) -> list[Job]:
    jobs, missing = [], []
    for c in config.TARGET_COMPANIES:
        got = None
        for slug in c["slugs"]:
            for ats_name, fn in ATS:
                try:
                    rows = fn(http, slug)
                except Exception:
                    continue
                if rows:
                    got = (ats_name, rows)
                    break
            if got:
                break
        if not got:
            missing.append(c["name"])
            continue
        for r in got[1]:
            jobs.append(Job(**r, source=f"{c['name']} ({got[0]})", org=c["name"],
                            hint="remote", target=True,
                            remote="remote" in (r["location"] + r["title"]).lower()))
    if missing and not jobs:
        raise RuntimeError("لم أجد لوحة توظيف لـ: " + ", ".join(missing))
    if missing:
        jobs.append(Job(title="__missing__", url="about:missing", source="__meta__",
                        snippet=", ".join(missing)))
    return jobs


# ============================================================== HTML عام (أفضل جهد)
def parse_generic_html(text: str, base: str, link_re: str, name: str, hint) -> list[Job]:
    soup = BeautifulSoup(text, "lxml")
    pat = re.compile(link_re)
    seen, out = set(), []
    for a in soup.find_all("a", href=True):
        href = urljoin(base, a["href"])
        if not pat.search(href):
            continue
        title = clean(a.get_text(" "))
        if len(title) < 6 or href in seen:
            continue
        seen.add(href)
        box = a.find_parent(["li", "article", "div", "tr"]) or a
        ctx = clean(box.get_text(" "), 600)
        org = ""
        if "unjobs.org" in href:     # في UNjobs اسم المنظمة يأتي بعد العنوان
            br = a.find_next_sibling("br")
            nxt = br.next_sibling if br else None
            org = clean(str(nxt))[:100] if isinstance(nxt, str) else ""
        out.append(Job(title=title, url=href, source=name, org=org, location="",
                       snippet=ctx, hint=hint,
                       trusted_gaza=(hint == "gaza" and "unjobs.org/duty_stations/gaza" in base),
                       remote=(hint == "remote" and "home-based" in base)))
    return out


def generic_html(http: Http, src: dict) -> list[Job]:
    r = http.get(src["url"])
    jobs = parse_generic_html(r.text, src["url"], src["link"], src["name"], src.get("hint"))
    if not jobs and re.search(r"no vacancies|no jobs|0 jobs|no results", r.text, re.I):
        return []                      # الصفحة سليمة لكن لا توجد وظائف حالياً
    if not jobs:
        raise RuntimeError("الصفحة فُتحت لكن لم أجد روابط وظائف (الموقع يعتمد JavaScript أو يمنع البوتات)")
    return jobs


# ============================================================== تنبيهات الوظائف من Gmail (IMAP)
def parse_alert_email(html_body: str, src: dict) -> list[Job]:
    soup = BeautifulSoup(html_body, "lxml")
    pat = re.compile(src["link"])
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        href = html.unescape(a["href"])
        if not pat.search(href):
            continue
        title = clean(a.get_text(" "), 200)
        if len(title) < 5 or re.search(r"(?i)^(apply|view|see|تقدم|عرض|more)", title):
            continue
        key = title.lower()
        if key in seen:
            continue
        seen.add(key)
        box = a.find_parent(["td", "tr", "table", "div", "li"]) or a
        ctx = clean(box.get_text(" "), 400)
        out.append(Job(title=title, url=href.split("&utm")[0], source=src["name"], snippet=ctx,
                       location=ctx.replace(title, "", 1)[:150], hint=src.get("hint")))
    return out


def email_alerts(http=None) -> list[Job]:
    import email
    import imaplib
    from datetime import datetime, timedelta
    user = os.environ.get("EMAIL_USER", "").strip()
    pwd = re.sub(r"[^A-Za-z0-9]", "", os.environ.get("EMAIL_APP_PASSWORD", ""))
    if not user or not pwd:
        raise RuntimeError("EMAIL_USER / EMAIL_APP_PASSWORD غير مضبوطين")
    since = (datetime.utcnow() - timedelta(days=config.EMAIL_ALERTS_DAYS)).strftime("%d-%b-%Y")
    jobs = []
    m = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    try:
        m.login(user, pwd)
        m.select("INBOX", readonly=True)
        for src in config.EMAIL_ALERT_SOURCES:
            typ, data = m.search(None, f'(SINCE {since} FROM "{src["from"]}")')
            for num in (data[0].split() if typ == "OK" and data and data[0] else [])[-30:]:
                typ, msg_data = m.fetch(num, "(BODY.PEEK[])")
                if typ != "OK":
                    continue
                msg = email.message_from_bytes(msg_data[0][1])
                for part in msg.walk():
                    if part.get_content_type() == "text/html":
                        body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
                        jobs += parse_alert_email(body, src)
    finally:
        try:
            m.logout()
        except Exception:
            pass
    return jobs


# ============================================================== Google for Jobs عبر JSearch
def jsearch(http: Http) -> list[Job]:
    key = os.environ.get("JSEARCH_API_KEY", "").strip()
    if not key:
        raise RuntimeError("JSEARCH_API_KEY غير مضبوط (اشترك مجاناً في JSearch على RapidAPI)")
    from datetime import datetime
    from zoneinfo import ZoneInfo
    hour = datetime.now(ZoneInfo(config.TIMEZONE)).hour
    if hour not in config.DIGEST_HOURS and not os.environ.get("JSEARCH_FORCE"):
        return []        # نوفّر الطلبات المجانية: يعمل فقط في ساعة الإيميل
    headers = {"X-RapidAPI-Key": key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"}
    jobs = []
    for q in config.JSEARCH_QUERIES:
        params = urlencode({"query": q["query"], "page": 1, "num_pages": 1,
                            "date_posted": config.JSEARCH_DATE_POSTED})
        data = http.get(f"https://jsearch.p.rapidapi.com/search?{params}", headers=headers).json()
        for d in data.get("data", []) or []:
            loc = ", ".join(filter(None, [d.get("job_city"), d.get("job_state"), d.get("job_country")]))
            if d.get("job_is_remote"):
                loc = (loc + ", Remote").strip(", ")
            jobs.append(Job(title=d.get("job_title", ""), url=d.get("job_apply_link") or d.get("job_google_link", ""),
                            source=f"{d.get('job_publisher') or 'Google Jobs'} (عبر JSearch)",
                            org=d.get("employer_name", ""), location=loc,
                            posted=(d.get("job_posted_at_datetime_utc") or "")[:10],
                            snippet=clean(d.get("job_description"), 2500), hint=q["hint"],
                            remote=bool(d.get("job_is_remote"))))
    return jobs


# ============================================================== RSS (ومنها فيسبوك)
def rss(http: Http, src: dict, facebook: bool = False) -> list[Job]:
    import feedparser
    r = http.get(src["url"])
    feed = feedparser.parse(r.content)
    out = []
    for e in feed.entries:
        title = clean(e.get("title", ""))
        body = clean(e.get("summary", "") or e.get("description", ""), 3000)
        if facebook and not any(w in (title + " " + body).lower() for w in config.JOB_POST_WORDS):
            continue
        org, _, t2 = title.partition(": ") if "weworkremotely" in src["url"] else ("", "", title)
        out.append(Job(title=(t2 or title)[:200] or body[:120], url=e.get("link", ""), source=src["name"],
                       org=org or src["name"].replace("FB - ", ""), location=e.get("region", ""),
                       posted=(e.get("published", "") or "")[:16], snippet=body, hint=src.get("hint"),
                       remote=src.get("hint") == "remote"))
    return out


# ============================================================== فيسبوك مباشرة (أفضل جهد)
FB_MSG = re.compile(r'"message":\{"text":"((?:[^"\\]|\\.){30,4000})"')


def facebook_page(http: Http, page_url: str) -> list[Job]:
    r = http.get(page_url, headers={"Accept": "text/html"})
    if "login" in r.url and "facebook.com/login" in r.url:
        raise RuntimeError("فيسبوك حوّل إلى صفحة تسجيل الدخول")
    out = []
    for i, m in enumerate(FB_MSG.finditer(r.text)):
        try:
            text = json.loads(f'"{m.group(1)}"')
        except json.JSONDecodeError:
            continue
        if not any(w in text.lower() for w in config.JOB_POST_WORDS):
            continue
        first = text.strip().splitlines()[0][:140]
        out.append(Job(title=first, url=f"{page_url}#post-{abs(hash(text)) % 10**10}",
                       source="Facebook", org=urlparse(page_url).path.strip("/"), snippet=text[:2000]))
    return out


# ============================================================== السجل
def all_sources():
    """قائمة (اسم، دالة) لكل المصادر."""
    srcs = [
        ("ReliefWeb", reliefweb),
        ("LinkedIn", linkedin),
        ("⭐ الشركات المستهدفة", target_companies),
        ("RemoteOK", remoteok),
        ("Remotive", remotive),
        ("Jobicy", jobicy),
        ("Working Nomads", workingnomads),
        ("Google Jobs: Indeed/Glassdoor/Devex/Idealist… (JSearch)", jsearch),
    ]
    srcs.append(("📧 تنبيهات الوظائف في Gmail", email_alerts))
    for s in config.HTML_SOURCES:
        srcs.append((s["name"], lambda h, s=s: generic_html(h, s)))
    for s in config.RSS_SOURCES:
        srcs.append((s["name"], lambda h, s=s: rss(h, s)))
    for s in config.FACEBOOK_RSS:
        srcs.append((s["name"], lambda h, s=s: rss(h, s, facebook=True)))
    for p in config.FACEBOOK_PAGES:
        srcs.append((f"Facebook: {urlparse(p).path.strip('/')}", lambda h, p=p: facebook_page(h, p)))
    return srcs
