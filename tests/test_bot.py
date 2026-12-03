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
