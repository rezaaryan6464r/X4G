# 🚀 X4G Gateway

دروازه (Gateway) سریع و مدرن برای تونل‌زنی VLESS روی WebSocket + HTTP Proxy، با داشبورد مدیریتی زیبا و قابلیت ساخت لینک‌های اختصاصی با محدودیت ترافیک.

---

## ✨ ویژگی‌ها

- 🔌 تونل VLESS over WebSocket (TLS 443)
- 🌐 HTTP Proxy داخلی
- 📊 داشبورد مدیریتی کامل (آمار، نمودار ترافیک، اتصالات زنده)
- 🔗 مدیریت لینک‌های نامحدود با محدودیت ترافیک اختصاصی (MB/GB)
- ✅ فعال/غیرفعال‌سازی هر لینک به‌صورت لحظه‌ای
- 📱 خروجی QR Code برای هر لینک
- 🛡️ Fingerprint Spoofing (Chrome)

---

## 1️⃣ Fork روی گیت‌هاب

ابتدا روی دکمه **Fork** کلیک کنید تا این ریپازیتوری را به حساب خود منتقل کنید.

---

## 2️⃣ Deploy روی Railway

1. وارد سایت [Railway.app](https://railway.app) شوید.
2. روی **New Project → Deploy from GitHub repo** کلیک کنید.
3. ریپازیتوری Fork شده را انتخاب کنید.
4. Railway به‌صورت خودکار پروژه را **Deploy** می‌کند.

> 💡 پس از دیپلوی، یک دامنه عمومی (Public Domain) برای سرویس خود از تنظیمات Railway فعال کنید تا متغیر `RAILWAY_PUBLIC_DOMAIN` به‌درستی مقداردهی شود.

---

## 3️⃣ اتصال به کانفیگ‌ها

پس از دیپلوی موفق:

1. به آدرس `https://your-app.up.railway.app/dashboard` بروید.
2. در صفحه **داشبورد کلی**، لینک VLESS پیش‌فرض (بدون محدودیت) را مشاهده و کپی کنید.
3. این لینک را در کلاینت دلخواه (v2rayNG، NekoBox، Streisand و...) وارد کنید.
4. برای ساخت لینک‌های جداگانه با محدودیت ترافیک، به بخش **مدیریت لینک‌ها** بروید.

---

## ⚠️ نکته مهم

تمام لینک‌ها و آمار مصرف به‌صورت **درون‌حافظه (in-memory)** ذخیره می‌شوند و با هر بار ری‌استارت سرویس روی Railway، ریست خواهند شد. برای ذخیره‌سازی دائمی، اتصال به یک دیتابیس (Redis یا PostgreSQL) پیشنهاد می‌شود.

---

## 📚 منابع هوش مصنوعی متن‌باز

راهنمای سه منبع متن‌باز (Hugging Face، Ollama، LangChain) همراه با روش استفاده و نمونه‌کدهای قابل اجرا:

- ⚡ [شروع سریع در ۵ دقیقه](docs/quickstart.fa.md)
- 📖 [docs/open-source-ai-resources.fa.md](docs/open-source-ai-resources.fa.md)
- 🖥️ [رابط گرافیکی چت محلی (بدون ترمینال)](local_ui/README.md)
- 🧪 [examples/ollama_chat.py](examples/ollama_chat.py) · [examples/hf_search.py](examples/hf_search.py) · [examples/langchain_rag.py](examples/langchain_rag.py)

```bash
python3 examples/ollama_chat.py --stream "سلام"
```

---

## ⚡ کیت فروش اتوماسیون (n8n)

[`automation_kit/`](automation_kit/README.fa.md) شامل **۵ ورک‌فلوی آمادهٔ ایمپورت n8n** (فرم→تلگرام،
گزارش فروش ووکامرس، پیگیری فاکتور، پاسخ خودکار تلگرام، ثبت لید در دیتابیس) + مدارک فروش
(پیام اول، جلسهٔ کشف نیاز، پیشنهادیه و قرارداد) + اسکریپت نصب روی سرور مشتری + صفحهٔ نمونه‌کار.

```bash
docker volume create n8n_data
docker run -it --rm -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
bash automation_kit/scripts/import-all.sh     # ایمپورت ورک‌فلوها
```

روش درآمد و قیمت‌گذاری: [`automation_kit/README.fa.md`](automation_kit/README.fa.md) ·
تحلیل گزینه‌های گیت‌هاب: [`docs/income-methods.fa.md`](docs/income-methods.fa.md)

---

## 💰 پک درآمدزایی با هوش مصنوعی (رایگان)

[`ai_pack/`](ai_pack/README.md) یک پک کامل و متن‌باز برای **فروش خدمات AI** است: ۶ سرویس آماده
(مقاله، بسته‌ی شبکه‌های اجتماعی، سئو، پرسش از اسناد، استخراج JSON، ایمیل فروش) + داشبورد فارسی RTL
+ سیستم کلید API و کردیت + ماشین‌حساب پیش‌فاکتور. بدون `pip install` و بدون کلید اجباری:

```bash
python3 ai_pack/server.py        # → http://localhost:8099
```

با Ollama (مدل محلی) بهترین کیفیت را می‌دهد و اگر مدلی در دسترس نباشد، خودکار روی موتور آفلاین
کار می‌کند. راهنمای درآمد، قیمت‌گذاری و API: [`ai_pack/README.md`](ai_pack/README.md)

---

<p align="center">X4G Gateway · پشتیبانی: <a href="https://t.me/Farajian2004f">@Farajian2004f</a></p>
