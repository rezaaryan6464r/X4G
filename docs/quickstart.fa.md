# ⚡ شروع سریع — از صفر تا چت با مدل متن‌باز در ۵ دقیقه

> نسخه‌ی کوتاه و کپی‌پیست. توضیح کامل هر منبع: [`open-source-ai-resources.fa.md`](open-source-ai-resources.fa.md)

---

## گام ۰ — سخت‌افزارت را بشناس (۳۰ ثانیه)

| سیستم شما | مدلی که اجرا کن |
|-----------|-----------------|
| ویندوز/مک معمولی، ۸ گیگ رم، بدون کارت گرافیک | `qwen3:4b` یا `phi4-mini` |
| ۱۶ گیگ رم یا بیشتر | `qwen3:8b` یا `llama3.2` |
| کارت گرافیک ۸ گیگ به بالا (RTX 3060/4060) | `qwen3:8b` ، `deepseek-r1:8b` |
| مک با تراشه M1/M2/M3/M4 | همان مدل‌ها، سرعت خوب |

اگر نمی‌دانی کارت گرافیک داری یا نه: `nvidia-smi` (لینوکس/ویندوز) یا «About This Mac» در مک.

---

## گام ۱ — نصب Ollama

| سیستم | کار |
|-------|-----|
| **ویندوز** | دانلود و نصب از [ollama.com/download](https://ollama.com/download) → برنامه بعد از نصب خودکار در پس‌زمینه اجرا می‌شود |
| **مک** | همان لینک، یا `brew install ollama` |
| **لینوکس** | `curl -fsSL https://ollama.com/install.sh \| sh` |

بررسی نصب:

```bash
ollama --version
```

---

## گام ۲ — اولین چت (مهم‌ترین گام)

```bash
ollama run qwen3:4b
```

- بار اول مدل دانلود می‌شود (~۳ گیگ، چند دقیقه) — اینترنت لازم است.
- بعد از ظاهر شدن `>>>` سؤال فارسی‌ات را بنویس و Enter بزن.
- خروج: `/bye`

مدل‌های دیگر برای امتحان:

```bash
ollama run qwen3:8b           # قوی‌تر، ۸+ گیگ رم می‌خواهد
ollama run llama3.2           # سبک و سریع
ollama run deepseek-r1:8b     # برای استدلال و ریاضی
```

اگر خطای `connection refused` گرفتی یعنی سرور بالا نیست:

```bash
ollama serve
```

---

## گام ۳ — استفاده از مدل در کد خودت

Ollama یک API محلی سازگار با OpenAI می‌دهد؛ **هیچ کلید API لازم نیست**.

**بدون نصب هیچ چیز (فقط پایتون ۳):**

```bash
python3 examples/ollama_chat.py --stream "یک تابع پایتون برای معکوس‌کردن رشته بنویس"
```

**با SDK رسمی OpenAI:**

```bash
pip install openai
```

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
print(client.chat.completions.create(
    model="qwen3:4b",
    messages=[{"role": "user", "content": "سلام! خودت را معرفی کن"}],
).choices[0].message.content)
```

**با curl (برای تست سریع از ترمینال):**

```bash
curl http://localhost:11434/api/generate -d '{"model":"qwen3:4b","prompt":"سلام","stream":false}'
```

---

## گام ۴ — اگر مدل بهتری خواستی: Hugging Face

```bash
pip install -U huggingface_hub
python3 examples/hf_search.py "persian text generation"
hf download <org>/<model>          # دانلود مدل مشخص
ollama run hf.co/<org>/<model>     # اجرای همان مدل با Ollama
```

برای مدل‌های محدود (gated) اول لاگین کن: `hf auth login`

---

## گام ۵ — اپ واقعی بساز: RAG روی اسناد خودت

```bash
pip install -U langchain-core langchain-ollama
ollama pull qwen3:4b
ollama pull nomic-embed-text       # مدل امبدینگ (~۲۷۴ مگ)

python3 examples/langchain_rag.py README.md "این پروژه چه ویژگی‌هایی دارد؟"
```

حالا همان دستور را روی هر فایلی بزن (قرارداد، مستندات، FAQ):

```bash
python3 examples/langchain_rag.py ~/Desktop/contract.txt "تاریخ پایان قرارداد چه زمانی است؟"
```

---

## 🔗 وصل‌کردن به اپ خودت (نمونه با FastAPI)

```python
# pip install fastapi uvicorn openai
from fastapi import FastAPI
from openai import OpenAI
from pydantic import BaseModel

app = FastAPI()
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

class Req(BaseModel):
    message: str

@app.post("/chat")
def chat(req: Req):
    r = client.chat.completions.create(
        model="qwen3:4b",
        messages=[{"role": "user", "content": req.message}],
    )
    return {"reply": r.choices[0].message.content}
```

```bash
uvicorn app:app --reload --port 8000
# تست: curl -X POST localhost:8000/chat -H 'Content-Type: application/json' -d '{"message":"سلام"}'
```

> ⚠️ اگر اپت داخل Docker است، `localhost` کار نمی‌کند. از `http://host.docker.internal:11434/v1`
> استفاده کن و Ollama را با `OLLAMA_HOST=0.0.0.0:11434` بالا بیاور.

---

## ✅ چک‌لیست خطاهای رایج

| نشانه | کار |
|-------|-----|
| `connection refused` | `ollama serve` |
| `model not found` | `ollama pull <model>` |
| خیلی کند | مدل کوچک‌تر (`qwen3:4b`) |
| `CUDA out of memory` | مدل کوچک‌تر یا `num_ctx` کمتر |
| `401` از Hugging Face | `hf auth login` |
| دانلود Hugging Face قطع شد | همان دستور را دوباره بزن (از کش ادامه می‌دهد) |

---

## 🎯 مسیر پیشنهادی یک‌هفته‌ای

| روز | کار |
|-----|-----|
| ۱ | نصب Ollama + چت با `qwen3:4b` |
| ۲ | امتحان ۳ مدل مختلف و مقایسه‌ی فارسی‌شان |
| ۳ | صدا زدن مدل از پایتون (`examples/ollama_chat.py`) |
| ۴ | ساخت `Modelfile` با پرامپت سیستمی خودت |
| ۵–۶ | RAG روی مستندات خودت (`examples/langchain_rag.py`) |
| ۷ | اتصال به اپ (FastAPI/داشبورد) |
