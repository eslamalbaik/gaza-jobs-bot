# 🧳 بوت وظائف غزة وعن بُعد

يجمع الوظائف كل ساعة من: ReliefWeb و LinkedIn و UNjobs و Devex و Idealist و Indeed و Glassdoor و SimplyHired و CareerBuilder و Computerjobs و DC Jobs و Global Health Council و CORE Group و RemoteOK و Remotive و Jobicy و Working Nomads و We Work Remotely و StillOpen و Twine و Emploitic، ومن لوحات التوظيف الرسمية للشركات المستهدفة (Canonical و Supabase و Tether و Metabase و Constructor و SquadIO و 20four7VA)، ومن صفحات فيسبوك التي تضيفها.

**يرسل لك إيميلاً الساعة 8 صباحاً و6 مساءً بتوقيت غزة** فيه الوظائف الجديدة فقط، مقسّمة إلى:
⭐ الشركات المستهدفة ← 📍 غزة (برمجة / مؤسسات) ← 🌍 عن بُعد (برمجة / مؤسسات).
الوظائف من مؤسسات قائمتك (`orgs.txt`) تظهر فوق مع علامة **من قائمتك**. وفي آخر كل إيميل تجد حالة كل مصدر (نجح أو فشل ولماذا).

## قواعد الفلترة
- **غزة**: كل الوظائف بدون فلترة، بشرط أن يكون مكان العمل في غزة (غزة، خانيونس، رفح، دير البلح، جباليا، النصيرات...). وظائف الضفة لا تظهر.
- **عن بُعد**: فقط البرمجة/IT أو وظائف المؤسسات، وفقط إذا كانت مفتوحة لمنطقتنا (Worldwide / Anywhere / EMEA / MENA / Middle East / Africa).
  أي وظيفة فيها مثلاً *Algeria only* أو *Algérie uniquement* أو *US only* تُستبعد.
- **الشركات المستهدفة**: كل وظائفها التي تكون Remote ومفتوحة لمنطقتنا، مهما كان المجال.

---

## التشغيل خطوة بخطوة (مرة واحدة، ربع ساعة)

### 1) أنشئ مستودع على GitHub
github.com ← **New repository** ← اسم مثل `gaza-jobs-bot` ← اختر **Private** ← ارفع كل ملفات هذا المجلد (بما فيها مجلد `.github`).

> انتبه: مجلد `.github` مخفي في بعض الأنظمة. الأسهل أن ترفعه بـ `git push`.

### 2) كلمة مرور تطبيق Gmail
1. فعّل التحقق بخطوتين على حساب Gmail.
2. افتح https://myaccount.google.com/apppasswords ← أنشئ كلمة مرور باسم `jobbot` ← انسخ الـ 16 حرفاً.

### 3) اسم تطبيق ReliefWeb (مجاني)
ReliefWeb أهم مصدر لوظائف المؤسسات في غزة، ويطلب **appname** معتمداً. سجّل واحداً من صفحة ReliefWeb API (apidoc.reliefweb.int)، مثل `eslam-gaza-jobs`، وانتظر الموافقة.
إلى أن تصل الموافقة، يكمل البوت عمله بباقي المصادر، ويظهر ReliefWeb في الإيميل كمصدر فاشل.

### 4) أضف الأسرار
في المستودع: **Settings ← Secrets and variables ← Actions ← New repository secret**

| الاسم | القيمة |
|---|---|
| `EMAIL_USER` | إيميل Gmail الذي يرسل (مثلاً eslamdv7@gmail.com) |
| `EMAIL_APP_PASSWORD` | كلمة مرور التطبيق من الخطوة 2 |
| `EMAIL_TO` | (اختياري) الإيميل المستلم، والافتراضي eslamdv7@gmail.com. يمكن كتابة أكثر من إيميل بينها فاصلة |
| `RELIEFWEB_APPNAME` | الاسم من الخطوة 3 |

### 5) شغّله
**Actions** ← فعّل الـ workflows ← **Gaza Jobs Bot** ← **Run workflow** ← فعّل خيار "أرسل الإيميل الآن".
بعد دقائق يصلك أول إيميل. بعدها يعمل البوت وحده كل ساعة، ويرسل فقط الساعة 8 و18.

---

## فيسبوك
فيسبوك يمنع القراءة بدون تسجيل دخول في أغلب الأحيان. لذلك عندك طريقتان في `jobbot/config.py`:
1. **الموصى بها:** خذ رابط صفحة المؤسسة (مثلاً صفحة ACTED Palestine)، وأدخله في **fetchrss.com** أو **rss.app** (مجاناً)، ثم ضع رابط الـ RSS الذي يعطيك إياه في `FACEBOOK_RSS`.
2. ضع رابط الصفحة مباشرة في `FACEBOOK_PAGES` (محاولة قراءة مباشرة، قد تنجح أحياناً).

في الطريقتين، البوت يأخذ فقط المنشورات التي فيها كلمات توظيف (وظيفة، شاغر، vacancy، hiring...).

## التعديل
كل الإعدادات في **`jobbot/config.py`**:
- `LINKEDIN_REMOTE_KEYWORDS`: كلمات البحث عن بُعد في LinkedIn.
- `IT_WORDS` / `NGO_WORDS`: كلمات التصنيف.
- `REMOTE_OK_REGIONS` / `REMOTE_BLOCK_PHRASES`: المناطق المقبولة والعبارات المرفوضة.
- `TARGET_COMPANIES`: أضف شركة باسمها و"slug" (الاسم كما يظهر في رابط صفحة وظائفها).
- `HTML_SOURCES`: أضف أي موقع، مثل Djoblik و Bab El Maal و Diaspire و Remoty و Sahla بعد أن تتأكد من روابطها.
- `DIGEST_HOURS`: مواعيد الإيميل.

ولإضافة مؤسسات لعلامة "من قائمتك"، عدّل `orgs.txt`.

## ملاحظات صريحة
- **LinkedIn / Indeed / Glassdoor / SimplyHired / CareerBuilder** تحظر البوتات، وخاصة من سيرفرات GitHub. البوت يقرأ صفحات LinkedIn العامة بدون حسابك، فلا خطر على حسابك، لكن هذه المصادر قد تفشل في بعض الأيام. أول ما تعرف ذلك من قسم "حالة المصادر" في الإيميل.
- **Devex / Idealist / StillOpen / Twine / Emploitic** قد تحتاج تعديل الرابط أو نمط الروابط في `HTML_SOURCES` إذا غيّرت تصميم مواقعها.
- إذا لم يُعثر على لوحة توظيف لشركة مستهدفة، يذكر الإيميل اسمها. عندها ابحث عن صفحة وظائفها وأضف الـ slug الصحيح.
- ذاكرة البوت (`state.json`) تُحفظ في المستودع تلقائياً، فلا تتكرر عليك نفس الوظيفة.

## التشغيل على جهازك (للتجربة)
```bash
pip install -r requirements.txt
python -m jobbot.main --dry-run     # لا يرسل، ينشئ digest_preview.html لتشوف شكل الإيميل
python -m pytest tests              # الاختبارات
```
