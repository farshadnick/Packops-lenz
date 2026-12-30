# PackOps PackTerm 1 v5.1.1 — سرویس خصوصی دوره

این بسته نسخهٔ مستقل وب‌اپ آموزشی PackTerm 1 v5.1.1 است. فایل‌های محتوا و رابط دقیقاً با v5.1.1 تأییدشده یکسان‌اند: ۳۱ درس، ۱۴۲ مرحله و پروژهٔ یکپارچهٔ پیش‌فروش خودرو PackAuto؛ ZIP تمرین ۱۸۶ فایل دارد. افزونه و سیاست دسترسی نسخهٔ v5 بدون تغییر مانده‌اند. WordPress فقط هویت و مجوز خرید/عضویت را تأیید می‌کند. HTML، کد و انیمیشن‌ها در خود سرویس و مرورگر اجرا می‌شوند. بنابراین برای هر دانشجو نیازی به یک Python runtime مجزا یا اجرای کد دلخواه سمت سرور نیست.

**روی production هنوز نصب/متصل نشده است.** ابتدا روی staging با حساب‌های آزمایشی تست کنید. نام مثال `learn.packops.ir` در فایل‌ها یک پیشنهاد است، نه دامنه‌ای که ایجاد یا تأیید شده باشد.

## معماری

```text
Student browser
   │ HTTPS
   ▼
Private PackTerm app ──302/303──► packops.ir / WordPress login
   │                                 │
   │                         WooCommerce: entitlement
   │◄──────── one-use code + state ──┘
   │
   ├── TLS backchannel (code + PKCE verifier + shared bridge key)
   │            └── WordPress Bridge plugin checks entitlement again
   ├── HttpOnly Secure session cookie + SQLite (server-side)
   └── protected HTML / JS / fonts / JSON / practice / ZIP
```

- فقط لینک عادی به PackTerm در پنل کاربری وردپرس لازم است. اگر WordPress قبلاً وارد شده باشد، همان نشست برای احراز هویت استفاده می‌شود؛ در غیر این صورت صفحهٔ ورود WordPress باز می‌شود.
- سرویس PackTerm هیچ‌وقت رمز WordPress کاربر را نمی‌گیرد.
- کد تصادفی ۲۵۶ بیتی با PKCE-S256، state متصل به مرورگر، مهلت کد ۶۰ ثانیه و مصرف اتمیک یک‌باره. جریان ورود ۵ دقیقه اعتبار دارد.
- نشست مستقل PackTerm با کوکی host-only، HttpOnly، Secure، SameSite=Lax و ذخیرهٔ فقط hash توکن سمت سرور. پیش‌فرض ۴ ساعت.
- همه مسیرهای محتوایی از جمله فایل JS، فونت، ZIP مثال‌ها و API مستقیماً پشت همان کنترل سمت سرور هستند؛ تنها /healthz اطلاعات عمومی بسیار محدود دارد.
- هر ۹۰ ثانیه مجوز حساب دوباره از WordPress بررسی می‌شود؛ مجوز لغوشده ۴۰۳، نبود نشست ۴۰۱، قطعی سرویس بررسی پس از سررسید ۵۰۳. هیچ دسترسی جدیدی هنگام نامعلوم بودن مجوز صادر نمی‌شود.
- پاسخ‌ها برای جلوگیری از نشت CDN/shared cache، با private/no-store منتشر می‌شوند. NGINX فقط پروکسی است، نه میزبان public asset.

## سیاست دسترسی PackTerm 1

پیش‌فرض روی **WooCommerce product ID 9309** است. 9309 شناسهٔ محصول PackTerm 1 است، نه لزوماً شناسهٔ دورهٔ Tutor LMS. WordPress باید user ID معتبر داشته باشد و سفارش دقیقاً متعلق به همان حساب باشد. ایمیل و نقش کاربری و صرف ورود به سایت هرگز ملاک دسترسی نیستند.

| وضعیت سفارش | نتیجهٔ پیش‌فرض |
|---|---|
| Completed و محصول/variation منطبق | مجاز، از جمله سفارش صفر ریالی که ادمین پس از تأیید ثبت‌نام/قسط مستقیم تکمیل کرده |
| Processing | غیرمجاز؛ فقط در صورت تأیید سیاست موجود می‌توان گزینهٔ paid processing را فعال کرد (تاریخ پرداخت + is_paid لازم است) |
| Pending، On hold، Cancelled، Failed، Refunded | غیرمجاز |
| هر سفارش دارای refund مالی | محافظه‌کارانه رد می‌شود، حتی partial refund، تا ادمین مغایرت را بررسی کند |
| سفارش بدون customer ID یا محصول دیگر | غیرمجاز |
| سفارش معتبر جدید کنار سفارش لغوشده قدیمی | مجاز |

حالت جداگانهٔ `tutor` هم وجود دارد: `PACKTERM_ENTITLEMENT_MODE=tutor` و شناسهٔ واقعی course برای `PACKTERM_RESOURCE_ID` در هر دو سمت. فقط enrollment completed همان user ID و course ID معتبر است. براساس API رسمی Tutor LMS (نسخه‌های جدید EnrollmentModel و API قدیمی tutor_utils) و تأیید مجدد رکورد تکمیل‌شدهٔ دیتابیس استفاده می‌شود. در این حالت 9309 را کورکورانه وارد نکنید. یک سیاست انتخاب می‌شود، نه OR خودکار؛ اگر نیاز به سیاست ترکیبی برای ثبت‌نام خاص دارید آن را پس از تطبیق دسترسی واقعی سایت پیاده کنید.

در صورت غیرفعال بودن WooCommerce/Tutor LMS، خطای دیتابیس، اشتباه شناسه یا اشتباه Secret، دسترسی صادر نمی‌شود. pagination محدود است؛ حسابی با بیش از ۵۰۰ سفارش واجد وضعیت ممکن است به بررسی دستی نیاز داشته باشد.

## نصب روی staging (سپس production پس از تأیید)

### ۱. تهیهٔ سرور و دامنه

- Docker Engine و Docker Compose v2 روی سرور لینوکسی نصب باشد. نسخه را چک کنید:
```bash
docker version
docker compose version
```
- دامنه یا زیردامنه‌ای که خودتان انتخاب می‌کنید، مثلاً `learn.packops.ir` را به IP سرور متصل کنید. TLS معتبر تهیه کنید.
- NGINX سایت عمومی باید دسترسی به پورت داخلی 8088 را از طریق HTTPS برقرار کند. پورت Docker روی loopback (127.0.0.1) منتشر می‌شود، **آن را عمومی نکنید**.
- NGINX و WordPress در HTTPS باید upstream خود را درست بشناسند. فقط reverse proxy مورداعتماد می‌تواند HTTPS را در WordPress فعال کند؛ هرگز هدر دلخواه مرورگر X-Forwarded-Proto را بدون بررسی منبع معتبر trust نکنید. خود سرویس PackTerm هیچ forward header را trust نمی‌کند و بر اساس origin ثابت + Host مجاز کار می‌کند.

### ۲. تنظیمات مشترک WordPress و PackTerm

از پوشه پروژه:
```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 32
# با ویرایشگر مورداعتماد مقدار تصادفی را در .env جایگزین کنید:
nano .env
```
متغیرهای مهم:

```dotenv
PACKTERM_PUBLIC_ORIGIN=https://learn.packops.ir
PACKTERM_WP_ORIGIN=https://packops.ir
PACKTERM_BRIDGE_KEY=<64 hex characters>
PACKTERM_ENTITLEMENT_MODE=woocommerce
PACKTERM_RESOURCE_ID=9309
PACKTERM_ENTITLEMENT_SECONDS=90
PACKTERM_SESSION_SECONDS=14400
PACKTERM_GATEWAY_PORT=8088
```

دامنهٔ واقعی خودتان را جایگزین کنید. کلید را در Git یا پیام یا JS قرار ندهید. فایل .env فقط روی سرور، با دسترسی مالک نگهداری شود. اپ از TLS با CA معتبر برای ارتباط با WordPress استفاده می‌کند و redirectهای backchannel را دنبال نمی‌کند.

### ۳. نصب افزونهٔ WordPress (ابتدا staging)

از افزونهٔ جداگانه `PackOps-PackTerm-Auth-Bridge.zip` استفاده کنید یا پوشهٔ `wordpress-plugin/packterm-auth-bridge` را روی staging نصب کنید.

در `wp-config.php` قبل از خط پایانی «That's all, stop editing!» چهار ثابت زیر را **با مقادیر واقعی و همان کلید ۶۴ رقم هگزادسیمال** اضافه کنید:

```php
define('PACKTERM_CALLBACK_URL', 'https://learn.packops.ir/auth/callback');
define('PACKTERM_BRIDGE_KEY', 'SAME_64_HEX_SECRET_AS_SERVICE');
define('PACKTERM_ENTITLEMENT_MODE', 'woocommerce');
define('PACKTERM_RESOURCE_ID', 9309);
define('PACKTERM_ALLOW_PAID_PROCESSING', false);
```

افزونه از WP-admin > Plugins > Add New > Upload Plugin نصب و Activate می‌شود. هنگام فعال‌سازی جدول کوچک کد یک‌بارمصرف با prefix وردپرس ساخته می‌شود. افزونه نقش‌ها، محصولات، سفارش‌ها و محتوای دوره را تغییر نمی‌دهد.

در WordPress یا CDN، endpointهای `/wp-admin/admin-post.php?action=packterm_authorize` و `/wp-json/packterm-bridge/v1/*` را از کش مستثنی کنید؛ کلید هدر `X-PackTerm-Bridge-Key`، code/state/verifier، بدنه‌های exchange و کوکی‌ها را لاگ نکنید. REST paths باید بدون تغییر، از اینترنت سرور PackTerm روی TLS دسترس‌پذیر باشند. در صورت IP ثابت سرور، POSTهای backchannel را در WAF به IP آن محدود کنید. تا قبل از تنظیم صحیح HTTPS و callback و مجوز، نصب user-facing فعال نکنید.

### ۴. اجرای سرویس

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:8088/healthz
docker compose logs --tail=80 app gateway
```

فایل `deploy/nginx-https.example.conf` الگوی reverse proxy میزبان است. اسم دامنه و مسیر واقعی certificate/key را اصلاح و فایل را مطابق روش میزبان نصب کنید. قبل از reload:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

در صورت داشتن reverse proxy موجود، فقط یک vhost اختصاصی زیر دامنه سرویس اضافه کنید. TLS عمومی در همین لایه terminate می‌شود. NGINX باید Host همان دامنهٔ PackTerm را ارسال کند. هیچ مسیر /static یا فایل offline نباید مستقیماً توسط web server یا bucket عمومی serve شود.

### ۵. اعتبارسنجی staging (الزامی قبل از رفتن به production)

با URL واقعی staging:

```bash
curl -fsS https://learn.packops.ir/healthz
curl -sS -D - -o /dev/null https://learn.packops.ir/
curl -sS -D - -o /dev/null https://learn.packops.ir/static/learn.js
curl -sS -D - -o /dev/null https://learn.packops.ir/static/course-labs.zip
curl -sS -D - -o /dev/null https://learn.packops.ir/api/chapters
```

- ناشناس: صفحهٔ اصلی redirect به login؛ فایل/JSON 401 و هیچ محتوای آموزشی.
- حسابی که عضو WordPress است ولی PackTerm 1 ندارد: 403.
- دانشجوی تأییدشدهٔ PackTerm 1 از مسیر رسمی خرید، دانشجوی اقساط مستقیم و سفارش manually completed نمونهٔ مجاز: 200، تمام ۶ دوره و درس فعال و انیمیشن‌ها مطابق نسخهٔ HTML.
- سفارش لغو/مرجوعی/pending و حساب اشتباه: 403.
- لغو یک مجوز صرفاً در staging و با حساب آزمایشی: رفرش پس از ۹۰ ثانیه 403. سپس حالت نمونه را به حالت قبل برگردانید.
- از پنل WordPress دکمهٔ «PackTerm 1» را به `https://learn.packops.ir/` (دامنهٔ واقعی) متصل کنید. برای خروج از **سرویس**، `/auth/logout` صفحهٔ تأیید و سپس POST هم‌مبدأ است؛ خروج از WordPress الزاماً نشست مستقل PackTerm را فوری از بین نمی‌برد. اگر در یک کامپیوتر مشترک استفاده می‌شود، خروج از هر دو ضروری است.
- بررسی Secure + HttpOnly + SameSite=Lax در DevTools و Cache-Control private/no-store در پاسخ‌ها.

**آزمون staging واقعی باید با نصب همان نسخه WooCommerce/Tutor LMS سایت و سیاست واقعی دوره انجام شود.** این بسته را بدون آن production-ready تلقی نکنید.

## تست‌های آفلاین توسعه

```bash
python3 -B tests/test_auth.py
python3 -B tests/test_production_config.py
php -l wordpress-plugin/packterm-auth-bridge/packterm-auth-bridge.php
php tests/test_wp_policy.php
# Optional browser smoke: install Playwright + Chromium locally, then:
CHROMIUM_PATH=/path/to/chromium python3 -B tests/test_browser_auth.py
```

تست‌های Python یک WordPress شبیه‌سازی‌شده فقط روی 127.0.0.1 راه می‌اندازند؛ هیچ ترافیکی به packops.ir واقعی ندارند. تست PHP کد واقعی افزونه را با APIهای استاب WordPress/WooCommerce/Tutor LMS می‌زند. وضعیت نسخهٔ نهایی v5.1.1: ۲۴ تست integration + ۴۰ تست PHP + ۱۱ تست config (مجموع ۷۵ تست) پاس شده‌اند، به‌علاوه smoke مرورگر (شامل مسیر پیش‌فروش، Infrastructure و CMS) و validation رسمی Compose. نسخهٔ v5.1 در Docker واقعی تست شده است؛ گزارش دقیق تست نسخهٔ v5.1.1 در tests/docker-smoke-output.txt خواهد بود. اتصال به WordPress واقعی و TLS دامنه نهایی همچنان باید در staging تأیید شود.

## تغییر نسخهٔ frontend

هیچ فایل آفلاین یا سورس repository از مسیرهای HTTP منتشر نیست. اجرای مستقیم course_app.py (فایل کتابخانهٔ محتوای دوره) عمداً مسدود شده؛ فقط auth_app.py با کنترل دسترسی جایگاه entrypoint دارد. برای اینکه رندر و محتوا مثل HTML نسخهٔ تأییدشده باقی بماند، فایل‌های frontend از همان پروژه کپی شده‌اند. برای نسخهٔ بعدی:

```bash
python3 sync_frontend.py /absolute/path/to/approved/PackTerm-project --version vNext
python3 -B tests/test_auth.py
docker compose up -d --build
```

قبل از انتشار، digest/تطبیق نسخه و آزمون کامل مرورگر را بررسی کنید. نسخهٔ قبلی static و فایل‌های مرتبط در پوشه frontend-backup-* برای rollback محلی حفظ می‌شوند. هنگام به‌روزرسانی, `auth_app.py` و bridge plugin مستقل می‌مانند. اگر در app.py جدید مسیر عمومی جدیدی اضافه شود، آن مسیر نیز از Gate عبور می‌کند؛ با هر نسخه دوباره تست کنید.

## عملیات، نگهداری و محدودیت‌ها

- نام compose project و SQLite volume مخصوص نسخهٔ private هستند و داده‌های پروژه Lab قبلی را تغییر نمی‌دهند. volume شامل session hashes و quiz history است؛ آن را عمومی نکنید. `docker compose down` volume را از بین نمی‌برد؛ **از down -v استفاده نکنید** مگر قصد پاک کردن داده‌ها دارید.
- یک instance از application برای این نسخه در Docker compose در نظر گرفته شده؛ SQLite volume برای همان instance. برای چند replica جداگانه به Redis/PostgreSQL مشترک برای نشست‌ها و تلاش‌های تمرین نیاز دارید.
- هیچ runtime دلخواه زبان سمت سرور اجرا نمی‌شود؛ نمونه‌های کد تمرینی محدود و محتوای تعاملی در مرورگر هستند. تاریخچهٔ quiz با شناسهٔ پایدار WordPress وابسته به کاربر است، اما نشانگر progress موجود frontend در localStorage مرورگر ذخیره می‌شود؛ در مرورگر مشترک ممکن است progress از کاربر قبلی دیده شود.
- کلید bridge به‌منزلهٔ credential سرویس است (نه کلید ادمین WP). آن را برای هر deployment جداگانه تولید، گردش و محدود کنید. اگر کلید نشت کرد: در دو سمت هماهنگ rotate کنید؛ با تغییر کلید، نشست‌ها و جریان‌های ورودیِ قبلی خودکار باطل می‌شوند. Docker admins می‌توانند env را بخوانند؛ دسترسی Docker را محدود کنید.
- WP logout به‌تنهایی نشست PackTerm را فوری revoke نمی‌کند؛ بازبینی خرید مستقل از وضعیت login WP و حداکثر عمر نشست ۴ ساعت است. لغو دسترسی در PackTerm بعد از حداکثر ۹۰ ثانیه در درخواست شبکهٔ بعدی سنجیده می‌شود.
- **DRM نیست.** دانشجوی مجاز می‌تواند فایل دریافتی یا حافظه/صفحهٔ فعلی مرورگر را ذخیره کند؛ جلوگیری قطعی از دوباره‌اشتراک محتوا بعد از تحویل عملی نیست. محتوای قبلاً بارگذاری‌شده ممکن است تا بازخوانی صفحه در مرورگر قابل مشاهده بماند. نسخهٔ standalone HTML را فقط به افراد مورداعتماد بدهید.
- لینک‌های اسلاید Google Drive/GitHub داخل محتوای آموزشی از مجوز سرویس مستقل‌اند. اگر می‌خواهید آن منابع هم فقط برای دانشجو باز شوند، دسترسی Drive/GitHub را جداگانه محدود کنید؛ پروکسی این سرویس نمی‌تواند آن‌ها را کنترل کند.
- ابتدا staging، سپس backup و review امنیتی مطابق WordPress واقعی، reverse proxy/CDN، و سیاست مجوز تأیید‌شده. برای توقف امن سرویس از docker compose down (بدون -v) استفاده کنید؛ غیرفعالسازی افزونه WordPress مانع صدور مجوز جدید می‌شود و بعد از سررسید بازبینی نیز دسترسی موجود قطع می‌شود. این first-party bridge پروتکل OAuth/OIDC عمومی یا سرویس SSO چند برنامه‌ای نیست.

## منابع رسمی

- WordPress custom REST permissions: https://developer.wordpress.org/rest-api/extending-the-rest-api/adding-custom-endpoints/
- WordPress wp_safe_redirect: https://developer.wordpress.org/reference/functions/wp_safe_redirect/
- WordPress wp_login_url: https://developer.wordpress.org/reference/functions/wp_login_url/
- WooCommerce wc_get_orders/HPOS: https://developer.woocommerce.com/docs/features/orders/wc-get-orders/
- WooCommerce order statuses: https://woocommerce.com/document/managing-orders/order-statuses/
- TutorLMS enrollment model (current source): https://github.com/themeum/tutor/blob/master/models/EnrollmentModel.php
- TutorLMS older API example (v3.9.0): https://github.com/themeum/tutor/blob/v3.9.0/classes/Utils.php
- TutorLMS manual enrollment: https://docs.themeum.com/tutor-lms/addons/enrollment/


## دارایی‌های بصری در ریپوی عمومی
فایل‌های فونت دارای مجوز ایران‌یکان ایکس و تصویر مربی در Git عمومی منتشر نشده‌اند. هنگام ساخت Docker، فایل‌های دقیق از میزبان رسمی PackOps Lab با HTTPS دریافت و SHA-256 هر فایل بررسی می‌شود. در صورت محدودیت دسترسی شبکهٔ build، نسخه‌های دارای مجوز خود را از بسته خصوصی در `static/assets/` قرار دهید؛ همان هش بررسی می‌شود. استفاده باید در چارچوب مجوز PackOps باشد. برای تست بدون Docker، قبل از آزمون‌ها `python3 fetch_brand_assets.py` را اجرا کنید. فایل‌های این پوشه در Git ignore هستند؛ هیچ‌گاه فایل HTML آفلاین، فونت‌ها، فایل .env یا دیتابیس را push نکنید. کنترل ورود فقط سرویس HTTP را پوشش می‌دهد؛ تا زمانی که Git عمومی است، فایل‌های محتوا از Git قابل خواندن‌اند.
