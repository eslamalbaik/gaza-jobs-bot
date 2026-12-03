"""بناء الإيميل وإرساله."""
from __future__ import annotations

import html
import os
import re
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from . import config

SECTIONS = [
    ("⭐ الشركات المستهدفة", lambda d: d.get("target")),
    ("📍 غزة — برمجة وتكنولوجيا", lambda d: d["where"] == "gaza" and d["cat"] == "it"),
    ("📍 غزة — المؤسسات والوظائف الأخرى", lambda d: d["where"] == "gaza" and d["cat"] != "it"),
    ("🌍 عن بُعد — برمجة وتكنولوجيا", lambda d: d["where"] == "remote" and d["cat"] == "it"),
    ("🌍 عن بُعد — مؤسسات ومجالات أخرى", lambda d: d["where"] == "remote" and d["cat"] != "it"),
]


def _e(s) -> str:
    return html.escape(str(s or ""))


def _card(d: dict) -> str:
    badges = []
    if d.get("my_org"):
        badges.append('<span style="background:#fff3cd;color:#7a5a00;padding:1px 6px;border-radius:4px;font-size:11px">من قائمتك</span>')
    meta = " · ".join(_e(x) for x in (d.get("org"), d.get("location"), d.get("posted")) if x)
    snip = _e(d.get("snippet", ""))[:220]
    return f"""
<tr><td style="padding:10px 12px;border-bottom:1px solid #eee;direction:ltr;text-align:left">
  <a href="{_e(d['url'])}" style="font-size:15px;font-weight:600;color:#0b57d0;text-decoration:none">{_e(d['title'])}</a>
  {' '.join(badges)}
  <div style="color:#444;font-size:13px;margin-top:3px">{meta}</div>
  <div style="color:#888;font-size:12px;margin-top:3px">{snip}{'…' if len(d.get('snippet', '')) > 220 else ''}</div>
  <div style="color:#aaa;font-size:11px;margin-top:3px">المصدر: {_e(d['source'])}</div>
</td></tr>"""


def build(jobs: list[dict], health: dict, slot_label: str) -> tuple[str, str]:
    n = len(jobs)
    subject = f"🧳 {n} وظيفة جديدة — غزة وعن بُعد ({slot_label})" if n else f"لا وظائف جديدة ({slot_label})"
    parts = [f"""<div dir="rtl" style="font-family:Tahoma,Arial,sans-serif;max-width:720px;margin:auto">
<h2 style="margin:0 0 4px">ملخص الوظائف — {_e(slot_label)}</h2>
<div style="color:#666;font-size:13px;margin-bottom:12px">{n} وظيفة جديدة منذ آخر رسالة</div>"""]
    used = set()
    for title, pred in SECTIONS:
        rows = [d for d in jobs if d["id"] not in used and pred(d)]
        if not rows:
            continue
        rows.sort(key=lambda d: d.get("posted", ""), reverse=True)   # الأحدث أولاً
        rows.sort(key=lambda d: not d.get("my_org"))                  # ثم مؤسسات قائمتك فوق
        used.update(d["id"] for d in rows)
        parts.append(f'<h3 style="background:#f3f6fb;padding:8px 12px;border-radius:6px;margin:18px 0 0">{title} ({len(rows)})</h3>'
                     f'<table width="100%" cellspacing="0" cellpadding="0">{"".join(_card(d) for d in rows)}</table>')
    # حالة المصادر
    ok = [f"{_e(k)} ({v['count']})" for k, v in health.items() if v["ok"]]
    bad = [f"{_e(k)}: {_e(v['error'])[:120]}" for k, v in health.items() if not v["ok"]]
    parts.append('<h4 style="margin-top:28px;color:#555">حالة المصادر في آخر تشغيل</h4>'
                 f'<div style="font-size:12px;color:#2e7d32">✅ {" · ".join(ok) or "—"}</div>')
    if bad:
        parts.append('<div style="font-size:12px;color:#b3261e;margin-top:6px">⚠️ لم تنجح:<br>'
                     + "<br>".join(bad) + "</div>")
    parts.append("</div>")
    return subject, "\n".join(parts)


def send(subject: str, body_html: str) -> None:
    user = os.environ["EMAIL_USER"].strip()
    # كلمة مرور التطبيق: نحذف المسافات وأي رموز غير لاتينية دخلت بالنسخ
    pwd = re.sub(r"[^A-Za-z0-9]", "", os.environ["EMAIL_APP_PASSWORD"])
    if len(pwd) != 16:
        raise RuntimeError(f"EMAIL_APP_PASSWORD يجب أن يكون 16 حرفاً إنجليزياً، الموجود {len(pwd)}")
    to = os.environ.get("EMAIL_TO") or config.EMAIL_TO_DEFAULT
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, f"Gaza Jobs Bot <{user}>", to
    msg.attach(MIMEText(body_html, "html", "utf-8"))
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port, timeout=60) as s:
        s.login(user, pwd)
        s.sendmail(user, [x.strip() for x in to.split(",")], msg.as_string())
