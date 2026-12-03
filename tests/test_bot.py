import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from jobbot import digest, main as m, sources
from jobbot.filters import classify, dedupe
from jobbot.sources import Job

LI_HTML = """
<li><div class="base-card" data-entity-urn="urn:li:jobPosting:4012345678">
<a class="base-card__full-link" href="https://ps.linkedin.com/jobs/view/it-officer-at-acted-4012345678?refId=x&trackingId=y"></a>
<h3 class="base-search-card__title">  IT Officer  </h3>
<h4 class="base-search-card__subtitle"><a>ACTED</a></h4>
<span class="job-search-card__location">Gaza, Gaza Strip, Palestinian Territory</span>
<time datetime="2026-12-01">1 hour ago</time></div></li>
<li><div class="base-card">
<a class="base-card__full-link" href="https://www.linkedin.com/jobs/view/9998887776"></a>
<h3 class="base-search-card__title">Accountant</h3>
<h4 class="base-search-card__subtitle"><a>Some Co</a></h4>
<span class="job-search-card__location">Tel Aviv, Israel</span></div></li>
"""

UNJOBS_HTML = """
<div class="job"><a class="jtitle" href="https://unjobs.org/vacancies/1764500000001">Protection Assistant, Gaza</a><br>UNRWA - United Nations Relief and Works Agency<span class="upd">Updated: 1 hour ago</span></div>
<div class="job"><a class="jtitle" href="/vacancies/1764500000002">WASH Engineer</a><br>UNICEF</div>
<a href="/about">About us page</a>
"""


def J(**kw):
    base = dict(title="t", url="https://x.org/j/1", source="S")
    base.update(kw)
    return Job(**base)


def test_linkedin_parse_and_filter():
    jobs = sources.parse_linkedin(LI_HTML, "gaza")
    assert len(jobs) == 2
    assert jobs[0].title == "IT Officer" and jobs[0].org == "ACTED"
    assert jobs[0].id == "linkedin:4012345678"
    kept = [d for d in map(classify, jobs) if d]
    assert len(kept) == 1                                     # Tel Aviv مرفوضة
    assert kept[0]["where"] == "gaza" and kept[0]["cat"] == "it" and kept[0]["my_org"]


def test_unjobs_trusted_gaza():
    jobs = sources.parse_generic_html(UNJOBS_HTML, "https://unjobs.org/duty_stations/gaza",
                                      r"unjobs\.org/vacancies/", "UNjobs (Gaza)", "gaza")
    assert [j.title for j in jobs] == ["Protection Assistant, Gaza", "WASH Engineer"]
    assert "UNICEF" in jobs[1].org
    assert all(classify(j)["where"] == "gaza" for j in jobs)   # حتى بدون كلمة Gaza


@pytest.mark.parametrize("loc,snippet,ok", [
    ("Worldwide", "", True),
    ("", "Remote. Open to candidates in EMEA.", True),
    ("Remote - MENA", "", True),
    ("Remote", "This role is US only.", False),
    ("Algeria", "Télétravail – Algérie uniquement", False),
    ("United States", "", False),
    ("Anywhere in the World", "", True),
])
def test_remote_eligibility(loc, snippet, ok):
    j = J(title="Senior Python Developer", location=loc, snippet=snippet, remote=True, hint="remote")
    assert (classify(j) is not None) == ok


def test_remote_non_relevant_dropped_but_target_kept():
    va = J(title="Sales Representative", location="Worldwide", remote=True, hint="remote")
    assert classify(va) is None                               # ليست برمجة ولا مؤسسات
    va.target = True
    assert classify(va)["where"] == "remote"                  # لكن 20four7VA شركة مستهدفة


def test_gaza_all_categories_kept():
    d = classify(J(title="Driver", location="Khan Younis", hint="gaza"))
    assert d and d["where"] == "gaza" and d["cat"] == "other"
    # ReliefWeb في الضفة بدون غزة → مرفوضة
    assert classify(J(title="Driver", location="Ramallah, oPt", hint="gaza", snippet="Based in Ramallah")) is None
    assert classify(J(title="Driver", location="oPt", hint="gaza", snippet="Duty station: Gaza City")) is not None


def test_dedupe_same_job_two_sources():
    a = classify(J(title="IT Officer", org="ACTED", location="Gaza", url="https://a.com/1"))
    b = classify(J(title="IT  Officer!", org="ACTED", location="Gaza", url="https://b.com/2"))
    assert len(dedupe([a, b])) == 1


def test_slots():
    tz = ZoneInfo("Asia/Gaza")
    assert m.current_slot(datetime(2026, 12, 1, 7, 30, tzinfo=tz)).strftime("%d %H") == "30 18"
    assert m.current_slot(datetime(2026, 12, 1, 8, 7, tzinfo=tz)).strftime("%d %H") == "01 08"
    assert m.current_slot(datetime(2026, 12, 1, 17, 59, tzinfo=tz)).strftime("%d %H") == "01 08"
    assert m.current_slot(datetime(2026, 12, 1, 23, 0, tzinfo=tz)).strftime("%d %H") == "01 18"


def test_ats_parsers(monkeypatch):
    class R:
        def __init__(self, d): self.d = d
        def json(self): return self.d

    class H:
        def get(self, url, **kw):
            if "greenhouse" in url and "/canonical/" in url:
                return R({"jobs": [{"title": "Python Engineer", "absolute_url": "https://job-boards.greenhouse.io/canonical/jobs/1",
                                    "location": {"name": "Home based - Worldwide"}, "updated_at": "2026-11-30T10:00:00Z",
                                    "content": "&lt;p&gt;Work from home&lt;/p&gt;"}]})
            if "ashbyhq" in url and url.endswith("/supabase"):
                return R({"jobs": [{"title": "Support Engineer", "jobUrl": "https://jobs.ashbyhq.com/supabase/2",
                                    "location": "Remote", "isRemote": True, "publishedAt": "2026-11-29"}]})
            raise RuntimeError("404")

    monkeypatch.setattr(sources.config, "TARGET_COMPANIES",
                        [{"name": "Canonical", "slugs": ["canonical"]}, {"name": "Supabase", "slugs": ["supabase"]},
                         {"name": "Ghost", "slugs": ["ghost-co"]}])
    jobs = sources.target_companies(H())
    real = [j for j in jobs if j.source != "__meta__"]
    assert {j.org for j in real} == {"Canonical", "Supabase"}
    assert jobs[-1].source == "__meta__" and "Ghost" in jobs[-1].snippet
    assert all(classify(j)["target"] for j in real)


def test_digest_builds():
    items = [classify(J(title="IT Officer", org="ACTED", location="Gaza", url="https://a/1")),
             classify(J(title="Backend Developer", location="Worldwide", remote=True, url="https://a/2"))]
    subj, body = digest.build(items, {"LinkedIn": {"ok": True, "count": 3, "error": ""},
                                      "Indeed": {"ok": False, "count": 0, "error": "HTTPError 403"}}, "2026-12-01 صباحاً")
    assert "2 وظيفة" in subj and "IT Officer" in body and "Indeed" in body and "من قائمتك" in body


def test_facebook_regex():
    page = '..."message":{"text":"\\u0625\\u0639\\u0644\\u0627\\u0646 \\u062a\\u0648\\u0638\\u064a\\u0641: \\u0645\\u0637\\u0644\\u0648\\u0628 \\u0645\\u0628\\u0631\\u0645\\u062c \\u0641\\u064a \\u063a\\u0632\\u0629 \\u0644\\u0644\\u0639\\u0645\\u0644"}...'
    texts = [json.loads(f'"{x.group(1)}"') for x in sources.FB_MSG.finditer(page)]
    assert texts and "مطلوب مبرمج" in texts[0]


JOBSPS_HTML = """
<div class="list-3"><a class="list-3--title list-3--row" href="https://www.jobs.ps/jobs/head-of-base-70247">
<div class="list-3--cell-1"><span>Head of Base - Gaza</span><div class="list--cell--company">Action Against Hunger AAH</div></div>
<div class="list-3--cell-1"><span class="tooltip">قطاع غزة</span></div><div class="list-3--cell-1">3, Dec</div></a>
<a class="list-3--title list-3--row" href="/jobs/%D9%85%D8%B7%D9%88%D8%B1-70300">
<div class="list-3--cell-1">مطور ويب<div class="list--cell--company">شركة س</div></div>
<div class="list-3--cell-1">قطاع غزة</div><div class="list-3--cell-1">2, Dec</div></a></div>
<a href="/locations/gaza-jobs">وظائف غزة</a>
"""


def test_jobsps_parse():
    jobs = sources.parse_jobsps(JOBSPS_HTML, "Jobs.ps (غزة)", "gaza")
    assert [j.title for j in jobs] == ["Head of Base - Gaza", "مطور ويب"]
    assert jobs[0].org == "Action Against Hunger AAH" and jobs[0].location == "قطاع غزة"
    ds = [classify(j) for j in jobs]
    assert all(d and d["where"] == "gaza" for d in ds)
    assert ds[1]["cat"] == "it" and ds[0]["my_org"]


def test_jsearch_skips_outside_digest_hours(monkeypatch):
    monkeypatch.setenv("JSEARCH_API_KEY", "x")
    monkeypatch.delenv("JSEARCH_FORCE", raising=False)
    monkeypatch.setattr(sources.config, "DIGEST_HOURS", [])
    assert sources.jsearch(None) == []


def test_jsearch_parse(monkeypatch):
    monkeypatch.setenv("JSEARCH_API_KEY", "x")
    monkeypatch.setenv("JSEARCH_FORCE", "1")

    class R:
        def json(self):
            return {"data": [{"job_title": "Backend Engineer", "employer_name": "Acme", "job_publisher": "Indeed",
                              "job_apply_link": "https://indeed.com/j/1", "job_country": "", "job_is_remote": True,
                              "job_posted_at_datetime_utc": "2026-12-02T10:00:00Z", "job_description": "Work from anywhere"}]}

    class H:
        def get(self, url, **kw):
            assert kw["headers"]["X-RapidAPI-Host"] == "jsearch.p.rapidapi.com"
            return R()

    jobs = sources.jsearch(H())
    assert jobs and jobs[0].source.startswith("Indeed") and jobs[0].remote
    assert classify(jobs[0])["where"] == "remote"


def test_filter_fixes_from_first_real_run():
    # logistics لم تعد تُصنّف برمجة (كانت تطابق gis)
    assert classify(J(title="Finance and Logistics Associate, Gaza", hint="gaza"))["cat"] != "it"
    assert classify(J(title="GIS Officer", location="Gaza", hint="gaza"))["cat"] == "it"
    # وظيفة في القدس تذكر غزة في الوصف فقط → مرفوضة
    assert classify(J(title="HEAD OF HR & FINANCE DEPARTMENT, JERUSALEM", hint="gaza",
                      snippet="operates across the Gaza Strip and the West Bank")) is None
    # مكان العمل غزة في الوصف → مقبولة
    assert classify(J(title="Supervision Environmental Engineer", hint="gaza",
                      snippet="Host entity country: State of Palestine Duty stations: Gaza (2)"))["where"] == "gaza"
    # LinkedIn: وظيفة في ماليزيا فيها Global في العنوان → مرفوضة
    assert classify(J(title="Manager, Global Data Governance", location="Bandar Sunway, Selangor, Malaysia",
                      remote=True, hint="remote")) is None


def test_reader_fallback_on_403(monkeypatch):
    class Resp:
        def __init__(self, code, text=""):
            self.status_code, self.text = code, text
        def raise_for_status(self):
            if self.status_code >= 400:
                raise sources.requests.HTTPError(str(self.status_code))
    calls = []
    h = sources.Http()
    def fake_get(url, **kw):
        calls.append(url)
        return Resp(403) if "r.jina.ai" not in url else Resp(200, JOBSPS_HTML)
    monkeypatch.setattr(h.s, "get", fake_get)
    jobs = sources.jobsps(h, {"name": "Jobs.ps (غزة)", "url": "https://www.jobs.ps/locations/gaza-jobs", "hint": "gaza", "pages": 1})
    assert len(jobs) == 2 and calls[-1].startswith("https://r.jina.ai/https://www.jobs.ps/")
