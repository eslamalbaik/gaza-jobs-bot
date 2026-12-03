"""
إعدادات البوت — عدّل هذا الملف فقط لتغيير الكلمات أو المصادر.
"""

TIMEZONE = "Asia/Gaza"
DIGEST_HOURS = [8, 18]          # مواعيد الإيميل بتوقيت غزة
EMAIL_TO_DEFAULT = "eslamdv7@gmail.com"
SEEN_TTL_DAYS = 60              # بعدها تُنسى الوظائف القديمة من الذاكرة

# ---------------------------------------------------------------- كلمات غزة
GAZA_WORDS = [
    "gaza", "غزة", "غزه", "khan younis", "khan yunis", "khan younes", "خانيونس", "خان يونس",
    "rafah", "رفح", "deir al-balah", "deir al balah", "deir el-balah", "deir el balah", "دير البلح",
    "jabalia", "jabalya", "جباليا", "nuseirat", "النصيرات", "beit lahia", "بيت لاهيا",
    "beit hanoun", "بيت حانون", "al-mawasi", "mawasi", "المواصي", "zawaida", "الزوايدة",
]

# ---------------------------------------------------------------- كلمات العمل عن بُعد
REMOTE_WORDS = [
    "remote", "home-based", "home based", "work from home", "wfh", "telecommut", "work from anywhere",
    "télétravail", "teletravail", "à distance", "عن بعد", "عن بُعد", "من المنزل",
]

# وظيفة Remote نقبلها فقط إذا كانت مفتوحة لمنطقتنا (أو لم تحدد منطقة)
REMOTE_OK_REGIONS = [
    "worldwide", "anywhere", "global", "work from anywhere", "emea", "mena", "middle east",
    "africa", "palestin", "gaza", "asia", "international", "any location", "all countries",
]
# وظيفة Remote نرفضها إذا كانت مقيّدة بدولة أخرى (كما نبّهت: Algeria only وغيرها)
REMOTE_BLOCK_PHRASES = [
    "algeria only", "algérie uniquement", "algerie uniquement", "depuis l'algérie", "depuis l’algérie",
    "résidant en algérie", "resident in algeria", "based in algeria",
    "us only", "usa only", "u.s. only", "united states only", "must be located in the us",
    "must reside in the us", "us citizens", "uk only", "canada only", "eu only", "europe only",
    "latam only", "india only", "philippines only", "australia only",
]

# ---------------------------------------------------------------- التصنيفات
IT_WORDS = [
    "developer", "software", "programmer", "engineer - software", "web ", "website", "full stack",
    "full-stack", "fullstack", "backend", "back-end", "frontend", "front-end", "python", "php",
    "laravel", "wordpress", "react", "node", "javascript", "django", "flutter", "mobile app",
    "devops", "database", "data analyst", "data scientist", "data engineer", "data management",
    "information management", "im officer", "it officer", "it assistant", "it support", "it specialist",
    "it coordinator", "ict", "information technology", "systems", "gis", "kobo", "power bi",
    "odoo", "erp", "cyber", "network", "qa engineer", "ui/ux", "ux", "مبرمج", "مطور", "برمجة",
    "تكنولوجيا المعلومات", "نظم معلومات", "تطوير مواقع",
]
NGO_WORDS = [
    "officer", "coordinator", "assistant", "manager", "meal", "m&e", "monitoring", "evaluation",
    "protection", "humanitarian", "program", "programme", "project", "cash", "shelter", "wash",
    "livelihood", "nutrition", "health", "education", "psychosocial", "mhpss", "logistic",
    "procurement", "finance", "hr ", "admin", "community", "gbv", "child", "ngo", "relief", "aid",
    "consultant", "consultancy", "focal point", "إغاثة", "منسق", "مشروع", "ضابط", "مساعد",
]

# كلمات تدل أن منشور فيسبوك هو إعلان وظيفة
JOB_POST_WORDS = [
    "vacancy", "vacancies", "hiring", "job opportunity", "call for applications", "we are looking",
    "apply", "recruitment", "position", "وظيفة", "وظائف", "شاغر", "إعلان توظيف", "اعلان توظيف",
    "فرصة عمل", "مطلوب", "التقديم", "تعلن", "توظيف",
]

# ---------------------------------------------------------------- LinkedIn (بدون تسجيل دخول)
LINKEDIN_GAZA_SEARCHES = [
    {"keywords": "", "location": "Gaza Strip"},
    {"keywords": "Gaza", "location": "Palestine"},
    {"keywords": "غزة", "location": "Palestine"},
]
LINKEDIN_REMOTE_KEYWORDS = [
    "software developer", "web developer", "full stack developer", "python developer",
    "wordpress developer", "laravel", "information management officer", "MEAL officer",
    "humanitarian", "data analyst",
]
LINKEDIN_REMOTE_LOCATIONS = ["Worldwide", "Algeria"]   # Algeria: للبحث عن Télétravail الجزائرية

# ---------------------------------------------------------------- مصادر HTML عامة (أفضل جهد)
# name: الاسم الذي يظهر في الإيميل
# url: صفحة نتائج البحث
# link: تعبير منتظم لروابط الوظائف داخل الصفحة
# hint: gaza / remote  (نوع الصفحة، يساعد الفلترة)
HTML_SOURCES = [
    {"name": "UNjobs (بحث: Gaza)", "url": "https://unjobs.org/search/Gaza",
     "link": r"unjobs\.org/vacancies/", "hint": "gaza"},
    {"name": "UNjobs (Remote / Home-based)", "url": "https://unjobs.org/duty_stations/home-based",
     "link": r"unjobs\.org/vacancies/", "hint": "remote"},
    {"name": "CORE Group", "url": "https://coregroup.org/jobs/",
     "link": r"coregroup\.org/(job|jobs|careers)/[^/?#]+", "hint": None},
    # ------- مواقع Remote إضافية
    {"name": "StillOpen", "url": "https://stillopen.work/",
     "link": r"stillopen\.work/(jobs?|j)/", "hint": "remote"},
    {"name": "Twine", "url": "https://www.twine.net/jobs",
     "link": r"twine\.net/jobs/[^?#]+", "hint": "remote"},
    {"name": "Emploitic (Télétravail)", "url": "https://emploitic.com/offres-d-emploi?search=t%C3%A9l%C3%A9travail",
     "link": r"emploitic\.com/entreprises/.+/offres-d-emploi/", "hint": "remote"},
    # ضع هنا روابط Djoblik / Bab El Maal / Diaspire / Remoty / Sahla عندما تتأكد منها، مثال:
    # {"name": "Remoty", "url": "https://.../jobs", "link": r"/jobs?/", "hint": "remote"},
]

# ---------------------------------------------------------------- Jobs.ps (فلسطين)
JOBSPS_PAGES = [
    {"name": "Jobs.ps (غزة)", "url": "https://www.jobs.ps/locations/gaza-jobs", "hint": "gaza", "pages": 3},
    {"name": "Jobs.ps (عن بعد)", "url": "https://www.jobs.ps/search?location=330", "hint": "remote", "pages": 2},
]

# مواقع تحظر سيرفرات GitHub (403): نعيد قراءتها عبر خدمة r.jina.ai المجانية
PROXY_FALLBACK_DOMAINS = ["jobs.ps"]

# ---------------------------------------------------------------- Google for Jobs عبر JSearch
# Indeed / Glassdoor / SimplyHired / CareerBuilder / Devex / Idealist تحظر سيرفرات GitHub مباشرة،
# لذلك نقرأ وظائفها من فهرس Google for Jobs عبر JSearch (RapidAPI، خطة مجانية 200 طلب/شهر).
# يحتاج سر JSEARCH_API_KEY. يعمل فقط عند موعد الإيميل (8 و18) ليبقى ضمن الحد المجاني:
# طلبين × مرتين يومياً × 30 = 120 طلب شهرياً.
JSEARCH_QUERIES = [
    {"query": "jobs in Gaza, Palestine", "hint": "gaza"},
    {"query": "remote software developer worldwide", "hint": "remote"},
]
JSEARCH_DATE_POSTED = "3days"

# ---------------------------------------------------------------- شركات مستهدفة ⭐
# البوت يجرب لوحات التوظيف الرسمية (Greenhouse / Lever / Ashby / Workable / Recruitee)
# بكل "slug" ويأخذ أول واحدة تشتغل. وظائفها تظهر أولاً في الإيميل بنجمة.
# كل وظائف هذه الشركات Remote تمر عبر فلتر المنطقة (Worldwide/EMEA/MENA/Africa...).
TARGET_COMPANIES = [
    {"name": "Canonical",   "slugs": ["canonical"]},
    {"name": "20four7VA",   "slugs": ["20four7va", "20four7"]},
    {"name": "Supabase",    "slugs": ["supabase"]},
    {"name": "Tether",      "slugs": ["tether", "tetherto", "tether-operations"]},
    {"name": "Metabase",    "slugs": ["metabase"]},
    {"name": "Constructor", "slugs": ["constructor", "constructorio", "constructor-io"]},
    {"name": "SquadIO",     "slugs": ["squadio", "squad-io"]},
]
# إذا عرفت رابط صفحة الوظائف الدقيق لشركة لم تنجح، أضفه في HTML_SOURCES بالأعلى.

# ---------------------------------------------------------------- RSS
# صفحات فيسبوك العامة: حوّل رابط الصفحة إلى RSS عبر fetchrss.com أو rss.app (مجاناً)
# وضع رابط الـ RSS هنا. البوت يأخذ فقط المنشورات التي فيها كلمات توظيف.
FACEBOOK_RSS = [
    # {"name": "FB - ACTED Palestine", "url": "https://fetchrss.com/rss/XXXX.xml"},
]
RSS_SOURCES = [
    {"name": "We Work Remotely (Programming)", "url": "https://weworkremotely.com/categories/remote-programming-jobs.rss", "hint": "remote"},
    {"name": "We Work Remotely (Full-Stack)", "url": "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss", "hint": "remote"},
]

# صفحات فيسبوك العامة التي يحاول البوت قراءتها مباشرة بدون تسجيل دخول (قد يمنعها فيسبوك)
FACEBOOK_PAGES = [
    # "https://www.facebook.com/ACTEDPalestine",
]
