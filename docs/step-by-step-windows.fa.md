# 🪟 راهنمای گام‌به‌گام ویندوز: از Ollama تا اپ

هر مرحله **یک کار** است. تا وقتی «خروجی درست» را ندیدی، به مرحله‌ی بعد نرو.
همه‌ی دستورها در **PowerShell** اجرا می‌شوند (Win + X → Terminal).

---

## مرحله ۱ — سلامت نصب

```powershell
ollama --version
```

✅ **درست:** یک شماره نسخه چاپ می‌شود (مثل `ollama version 0.3x.x`)
❌ **خطا:** `not recognized` → Ollama نصب نیست یا مسیرش در PATH نیست. از [ollama.com/download](https://ollama.com/download) نصب کن و PowerShell را ببند و باز کن.

---

## مرحله ۲ — مدل نصب‌شده

```powershell
ollama list
```

✅ **درست:** یک خط مثل `qwen3.5:latest   6.6 GB` می‌بینی.
❌ **خالی بود:** `ollama pull qwen3.5:latest` (حدود ۶.۶ گیگ دانلود).

---

## مرحله ۳ — تست مدل در ترمینال (مهم‌ترین مرحله)

```powershell
ollama run qwen3.5:latest
```

بعد از ظاهر شدن `>>>` این را بنویس و Enter بزن:

```text
سلام، خودت را در یک جمله معرفی کن
```

✅ **درست:** پاسخ فارسی می‌گیری.
سپس خروج:

```text
/bye
```

❌ **گیر کردی یا خطا داد:** مدل مشکل دارد؛ برو مرحله ۸.

> اگر این مرحله درست شد، یعنی مدل و سخت‌افزار و سرور همه سالم‌اند و مشکل فقط از تنظیمات اپ است.

---

## مرحله ۴ — تست API از PowerShell

کل این بلوک را یک‌جا کپی کن و Enter بزن:

```powershell
$body = @{
  model    = "qwen3.5:latest"
  messages = @(@{ role = "user"; content = "سلام، یک جمله بگو" })
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri http://localhost:11434/v1/chat/completions `
  -Method Post -ContentType "application/json" -Body $body |
  Select-Object -ExpandProperty choices |
  Select-Object -ExpandProperty message |
  Select-Object -ExpandProperty content
```

✅ **درست:** یک جمله فارسی چاپ می‌شود.
❌ **`connection refused`:** Ollama در سینی سیستم (کنار ساعت) نیست → برنامه‌ی Ollama را باز کن.
❌ **۴۰۴ / model not found:** اسم مدل غلط است؛ خروجی `ollama list` را عیناً بگذار.
❌ **جواب خالی:** برو مرحله ۷ (حالت thinking).

---

## مرحله ۵ — تصمیم

| نتیجه‌ی مرحله ۴ | کاری که می‌کنی |
|------------------|----------------|
| جواب گرفتی | فقط اپ را تنظیم کن → **مرحله ۶** |
| جواب نگرفتی | **مرحله ۷** |

---

## مرحله ۶ — تنظیم اپ (یکی‌یکی، بعد از هر فیلد تست کن)

### ۶.۱ — نوع اتصال
اگر اپ گزینه‌ی **Provider** دارد، آن را روی **Ollama** بگذار.
اگر ندارد و فقط **OpenAI-compatible / Custom** دارد، مرحله ۶.۲ را با `/v1` انجام بده.

### ۶.۲ — آدرس (Base URL)

| حالت اپ | مقداری که وارد می‌کنی |
|----------|------------------------|
| Provider = Ollama | `http://localhost:11434` |
| OpenAI-compatible | `http://localhost:11434/v1` |

> دقت کن: **بدون** فاصله، **بدون** اسلش آخر، و هیچ‌وقت `ollama.com`.

بعد روی دکمه‌ی Test/Check اپ بزن.

### ۶.۳ — کلید API
هر رشته‌ی غیرخالی، مثلاً:

```text
ollama
```

> کلید ابری (`ollama.com/settings/keys`) یا کلید DeepSeek را **نگذار**؛ برای localhost هیچ کلیدی لازم نیست و همان باعث خطای ۴۰۱ می‌شود.

### ۶.۴ — نام مدل
دقیقاً همان چیزی که در `ollama list` بود:

```text
qwen3.5:latest
```

نکته: تگ `:latest` را حذف نکن. `qwen3.5` تنها هم معمولاً قبول است، ولی با تگ مطمئن‌تر است.

### ۶.۵ — تست در اپ
یک پیام بفرست: «سلام». اگر پاسخ داد، تمام است.

---

## مرحله ۷ — اگر در اپ جواب خالی یا خطا بود

### ۷.۱ — حالت thinking را خاموش کن
این مدل قابلیت استدلال دارد و بعضی کلاینت‌ها نمی‌توانند آن را نمایش دهند.
- اگر اپ گزینه‌ی Reasoning / Thinking دارد → خاموش
- یا در پرامپت اول بنویس: `/no_think`
- یا اگر اپ اجازه‌ی پارامتر می‌دهد: `"think": false`

### ۷.۲ — کانتکست را کم کن
کانتکست این مدل ۲۶۲٬۱۴۴ است و روی رم کم باعث کندی/OOM می‌شود.

```powershell
@"
FROM qwen3.5:latest
PARAMETER num_ctx 8192
"@ | Set-Content -Encoding ascii Modelfile

ollama create qwen35-fast -f Modelfile
```

بعد در اپ نام مدل را بگذار: `qwen35-fast`

### ۷.۳ — اگر اپ داخل Docker یا WSL است
`localhost` کار نمی‌کند. در اپ بگذار:

```text
http://host.docker.internal:11434/v1
```

و Ollama را برای شبکه باز کن (قبلش Ollama را کامل ببند، از سینی سیستم Exit):

```powershell
[Environment]::SetEnvironmentVariable("OLLAMA_HOST","0.0.0.0:11434","User")
# بعد Ollama را از منوی استارت باز کن
```

### ۷.۴ — اگر اپ وب است (مرورگر)
خطای CORS می‌دهد؛ Ollama را با این متغیر بالا بیاور:

```powershell
[Environment]::SetEnvironmentVariable("OLLAMA_ORIGINS","*","User")
# Ollama را ببند و باز کن
```

---

## مرحله ۸ — اگر حتی مرحله ۳ کار نکرد

```powershell
ollama ps          # مدل در حافظه هست؟
ollama rm qwen3.5:latest
ollama pull qwen3.5:latest
```

- اگر `CUDA out of memory` یا سیستم هنگ کرد → مدل سنگین است: `ollama pull qwen3:4b` و همان را در اپ بگذار.
- اگر دانلود نیمه‌کاره ماند → همان `ollama pull` را دوباره بزن (از کش ادامه می‌دهد).

---

## 📝 چیزی که اگر گیر کردی برایم بفرست

1. خروجی `ollama list`
2. خروجی مرحله ۴ (هر چه چاپ شد، حتی خطا)
3. **اسم اپ** و متن کامل خطایش
4. اینکه اپ گزینه‌ی «Ollama» دارد یا فقط «OpenAI-compatible»
