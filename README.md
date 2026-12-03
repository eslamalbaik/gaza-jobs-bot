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

## الإعداد (مرة واحدة)

### 1) كلمة مرور تطبيق Gmail
1. فعّل التحقق بخطوتين على حساب Gmail.
2. افتح https://myaccount.google.com/apppasswords ← أنشئ كلمة مرور باسم `jobbot` ← انسخ الـ 16 حرفاً.

### 2) اسم تطبيق ReliefWeb (مجاني)
ReliefWeb أهم مصدر لوظائف المؤسسات في غزة، ويطلب **appname** معتمداً. سجّل واحداً من صفحة ReliefWeb API (apidoc.reliefweb.int)، مثل `eslam-gaza-jobs`، وانتظر الموافقة.
إلى أن تصل الموافقة، يكمل البوت عمله بباقي المصادر، ويظهر ReliefWeb في الإيميل كمصدر فاشل.

### 3) أضف الأسرار
في المستودع: **Settings ← Secrets and variables ← Actions ← New repository secret**

| الاسم | القيمة |
|---|---|
| `EMAIL_USER` | إيميل Gmail الذي يرسل (مثلاً eslamdv7@gmail.com) |
| `EMAIL_APP_PASSWORD` | كلمة مرور التطبيق من الخطوة 1 |
| `EMAIL_TO` | (اختياري) الإيميل المستلم، والافتراضي eslamdv7@gmail.com |
| `RELIEFWEB_APPNAME` | الاسم من الخطوة 2 |

### 4) شغّله
**Actions** ← **Gaza Jobs Bot** ← **Run workflow** ← فعّل خيار "أرسل الإيميل الآن".
بعد دقائق يصلك أول إيميل. بعدها يعمل البوت وحده كل ساعة، ويرسل فقط الساعة 8 و18.

---

## فيسبوك
فيسبوك يمنع القراءة بدون تسجيل دخول في أغلب الأحيان. لذلك عندك طريقتان في `jobbot/config.py`:
1. **الموصى بها:** خذ رابط صفحة المؤسسة، وأدخله في **fetchrss.com** أو **rss.app** (مجاناً)، ثم ضع رابط الـ RSS في `FACEBOOK_RSS`.
2. ضع رابط الصفحة مباشرة في `FACEBOOK_PAGES` (قد تنجح أحياناً).

في الطريقتين، البوت يأخذ فقط المنشورات التي فيها كلمات توظيف.

## التعديل
كل الإعدادات في **`jobbot/config.py`**:
- `LINKEDIN_REMOTE_KEYWORDS`: كلمات البحث عن بُعد في LinkedIn.
- `IT_WORDS` / `NGO_WORDS`: كلمات التصنيف.
- `REMOTE_OK_REGIONS` / `REMOTE_BLOCK_PHRASES`: المناطق المقبولة والعبارات المرفوضة.
- `TARGET_COMPANIES`: الشركات المستهدفة و"slug" كل شركة.
- `HTML_SOURCES`: أضف أي موقع، مثل Djoblik و Bab El Maal و Diaspire و Remoty و Sahla بعد أن تتأكد من روابطها.
- `DIGEST_HOURS`: مواعيد الإيميل.

ولإضافة مؤسسات لعلامة "من قائمتك"، عدّل `orgs.txt`.

## ملاحظات صريحة
- **LinkedIn / Indeed / Glassdoor / SimplyHired / CareerBuilder** تحظر البوتات، وخاصة من سيرفرات GitHub. البوت يقرأ صفحات LinkedIn العامة بدون حسابك، فلا خطر على حسابك، لكن هذه المصادر قد تفشل في بعض الأيام. تعرف ذلك من قسم "حالة المصادر" في الإيميل.
- **Devex / Idealist / StillOpen / Twine / Emploitic** قد تحتاج تعديل الرابط في `HTML_SOURCES` إذا غيّرت تصميم مواقعها.
- ذاكرة البوت (`state.json`) تُحفظ في المستودع تلقائياً، فلا تتكرر عليك نفس الوظيفة.

## التشغيل على جهازك (للتجربة)
```bash
pip install -r requirements.txt
python -m jobbot.main --dry-run     # لا يرسل، ينشئ digest_preview.html
python -m pytest tests              # الاختبارات
```
