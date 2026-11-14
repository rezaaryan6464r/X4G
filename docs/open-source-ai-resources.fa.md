# 🤖 سه منبع متن‌باز هوش مصنوعی + راهنمای استفاده

این سند سه منبع متن‌باز و رایگان (open-source / open-weights) را معرفی می‌کند که کنار هم یک زنجیره‌ی کامل می‌سازند:
**پیدا کردن مدل → اجرای مدل → ساختن اپلیکیشن با مدل**.

> همه‌ی نمونه‌کدهای این سند در پوشه‌ی [`examples/`](../examples) همین ریپازیتوری، آماده و قابل اجرا هستند.

---

## 📋 خلاصه در یک نگاه

| # | منبع | نقش | لایسنس | پیش‌نیاز سخت‌افزاری | مناسب برای |
|---|------|-----|--------|---------------------|------------|
| ۱ | **Hugging Face Hub** | بازار مدل/دیتاست + کتابخانه‌های `transformers` و `huggingface_hub` | خودِ پلتفرم رایگان؛ لایسنس هر مدل جداست | ندارد (برای دانلود) / GPU برای آموزش | پیدا کردن، دانلود و فاین‌تیون مدل |
| ۲ | **Ollama** | اجرای مدل روی سیستم خودت با یک دستور و یک API محلی | MIT | ۸ گیگ رم برای مدل‌های ۳–۴B | چت/تست محلی، حریم خصوصی، سرعت توسعه |
| ۳ | **LangChain** | چارچوب ساخت اپ: زنجیره، RAG، ابزار، ایجنت | MIT | همان سخت‌افزار مدل | تبدیل مدل به محصول/سرویس |

**مسیر پیشنهادی برای شروع:** نصب Ollama → اجرای `qwen3:8b` → اگر مدل بهتری خواستی در Hugging Face بگرد → با LangChain روی همان مدل RAG/اپ بساز.

---

## 1️⃣ Hugging Face Hub — بزرگ‌ترین منبع مدل و دیتاست

### چیست؟
بزرگ‌ترین مخزن عمومی مدل‌ها، دیتاست‌ها و دموهای هوش مصنوعی. بیش از یک میلیون مخزن مدل با
لایسنس‌های متنوع (Apache 2.0، MIT، Gemma، Llama Community و…). دو کتابخانه‌ی کلیدی دارد:

- `huggingface_hub` → دانلود/آپلود فایل و مدل، CLI با نام `hf`
- `transformers` → بارگذاری و اجرای مدل در پایتون (متن، تصویر، صدا، چندوجهی)

### نصب و ورود

```bash
pip install -U huggingface_hub transformers
# برای مدل‌های محدود (gated) یا آپلود، لاگین لازم است:
hf auth login                 # در نسخه‌های قدیمی‌تر: huggingface-cli login
hf auth whoami
```

توکن را می‌توانی به‌جای لاگین، در متغیر محیطی بگذاری: `export HF_TOKEN=hf_xxx`

### روش استفاده (انتخاب، دانلود، اجرا)

**۱. جست‌وجو از ترمینال یا API**

```bash
python3 examples/hf_search.py --limit 5 "persian text generation"
python3 examples/hf_search.py --task automatic-speech-recognition "whisper"
```

**۲. دانلود یک مدل**

```bash
hf download google/pegasus-xsum --local-dir ./models/pegasus
# یا در پایتون:
python3 -c "from huggingface_hub import hf_hub_download; print(hf_hub_download('google/pegasus-xsum','config.json'))"
```

**۳. اجرای مدل با transformers**

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "Qwen/Qwen2.5-1.5B-Instruct"       # نمونه‌ی سبک و Apache 2.0
tok = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id, device_map="auto")

messages = [{"role": "user", "content": "یک جمله درباره‌ی ایران بنویس."}]
inputs = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt").to(model.device)
out = model.generate(inputs, max_new_tokens=120)
print(tok.decode(out[0][inputs.shape[-1]:], skip_special_tokens=True))
```

> 💡 اگر کارت گرافیک نداری، `transformers` را رها نکن؛ فقط مدل‌های کوچک (۰.۵B–۳B) یا نسخه‌های
> کوانتایز (AWQ/GPTQ/GGUF) را انتخاب کن. اجرای مدل‌های بزرگ‌تر روی CPU با **Ollama/llama.cpp** راحت‌تر است.

### نکات مهم
- **لایسنس هر مدل را چک کن**؛ پلتفرم رایگان است، ولی شرط استفاده از وزن‌ها متفاوت است
  (مثلاً Llama Community License برای شرکت‌های بزرگ محدودیت کاربر ماهانه دارد).
- قبل از دانلود چند گیگابایتی، به ستون `downloads` و تب `Files and versions` نگاه کن؛
  دنبال فایل `.gguf` بگرد اگر می‌خواهی با Ollama/llama.cpp اجرا کنی.
- برای اجرای مستقیم هر مخزن با Ollama: `ollama run hf.co/<org>/<model>`

---

## 2️⃣ Ollama — اجرای مدل متن‌باز روی سیستم خودت

### چیست؟
«Docker مدل‌های زبانی»: نصب تک‌دستوری، دانلود خودکار مدل، مدیریت حافظه و GPU، و یک
**API محلی سازگار با OpenAI** روی پورت `11434`. لایسنس خودش MIT است و مدل‌های کتابخانه‌اش
رایگان دانلود می‌شوند (لایسنس هر مدل جداست).

### نصب

```bash
# Linux
curl -fsSL https://ollama.com/install.sh | sh
# macOS / Windows: نصب‌کننده از https://ollama.com/download
# Docker
docker run -d -p 11434:11434 -v ollama:/root/.ollama --name ollama ollama/ollama
```

### دستورهای روزمره

```bash
ollama run qwen3:8b        # دانلود (بار اول) + چت تعاملی
ollama pull qwen3:8b       # فقط دانلود
ollama list                # مدل‌های نصب‌شده
ollama ps                  # مدل‌های در حال اجرا در حافظه
ollama rm qwen3:8b         # حذف برای آزادکردن فضا
ollama serve               # اجرای سرور (اگر سرویس بالا نیست)
/bye                       # خروج از چت
```

### روش استفاده از API

**با curl**

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "qwen3:8b",
  "prompt": "یک شعار تبلیغاتی برای یک فروشگاه کتاب بنویس",
  "stream": false
}'
```

**با پایتون و SDK رسمی OpenAI** (بدون هیچ کلید واقعی)

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
resp = client.chat.completions.create(
    model="qwen3:8b",
    messages=[{"role": "user", "content": "FastAPI را در ۳ خط توضیح بده"}],
    temperature=0.2,
)
print(resp.choices[0].message.content)
```

**نمونه‌ی بدون وابستگی در همین ریپو** (فقط کتابخانه‌ی استاندارد پایتون):

```bash
python3 examples/ollama_chat.py "سلام، خودت را معرفی کن"
python3 examples/ollama_chat.py --stream --model llama3.2 "یک هایکو بنویس"
```

### شخصی‌سازی مدل با `Modelfile`

```dockerfile
FROM qwen3:8b
SYSTEM "تو دستیار فارسی‌زبان تیم X4G هستی؛ کوتاه و دقیق جواب بده."
PARAMETER temperature 0.3
```

```bash
ollama create x4g-assistant -f Modelfile
ollama run x4g-assistant
```

### سرویس‌دهی به شبکه (مثلاً داخل کانتینر یا سرور دیگر)

```bash
OLLAMA_HOST=0.0.0.0:11434 ollama serve
# سپس در کد: base_url="http://<server-ip>:11434/v1"
```

> ⚠️ پورت `11434` را بدون احراز هویت عمومی نکن؛ پشت Nginx با Basic Auth یا در شبکه‌ی خصوصی بگذار.
> برای بار ترافیک بالا و چند کاربر هم‌زمان، به‌جای Ollama از **vLLM** یا **llama.cpp server** استفاده کن.

---

## 3️⃣ LangChain — تبدیل مدل به اپلیکیشن

### چیست؟
چارچوب متن‌باز برای ترکیب مدل با ابزارها: قالب پرامپت، زنجیره (LCEL)، RAG روی اسناد خودت،
حافظه‌ی گفتگو، خروجی ساختارمند (JSON/Pydantic) و ایجنت. با Ollama کاملاً محلی کار می‌کند
و در صورت نیاز فقط یک خط عوض می‌شود تا به مدل ابری وصل شوی.

### نصب

```bash
pip install -U langchain-core langchain-ollama
ollama pull qwen3:8b          # مدل چت
ollama pull nomic-embed-text  # مدل امبدینگ برای RAG
```

### روش استفاده

**۱. چت و زنجیره (LCEL)**

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama

llm = ChatOllama(model="qwen3:8b", base_url="http://localhost:11434", temperature=0)
prompt = ChatPromptTemplate.from_messages([
    ("system", "تو یک مترجم حرفه‌ای فارسی↔انگلیسی هستی."),
    ("human", "{text}"),
])
chain = prompt | llm | StrOutputParser()
print(chain.invoke({"text": "Open source AI is eating the world."}))
```

**۲. خروجی ساختارمند (JSON قابل اعتماد)**

```python
from pydantic import BaseModel, Field

class Ticket(BaseModel):
    title: str = Field(description="عنوان کوتاه مشکل")
    severity: str = Field(description="low | medium | high")
    tags: list[str]

structured = ChatOllama(model="qwen3:8b", temperature=0).with_structured_output(Ticket)
print(structured.invoke("کاربر می‌گوید پرداخت انجام شده ولی اشتراک فعال نشده و پول کم شده."))
```

**۳. RAG روی اسناد خودت** (پاسخ بر اساس فایل، نه حافظه‌ی مدل)

```bash
python3 examples/langchain_rag.py README.md "این پروژه چه ویژگی‌هایی دارد؟"
```

اسکریپت بالا فایل را تکه‌تکه می‌کند، با `nomic-embed-text` امبد می‌گیرد، مرتبط‌ترین تکه‌ها را
به مدل می‌دهد و پاسخ می‌سازد. برای محیط واقعی، جای شباهت کسینوسی در حافظه را با
**Chroma / FAISS / pgvector** عوض کن:

```python
# pip install langchain-chroma
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

store = Chroma(collection_name="x4g_docs", embedding_function=OllamaEmbeddings(model="nomic-embed-text"))
store.add_texts(chunks)
docs = store.similarity_search("محدودیت ترافیک لینک‌ها", k=4)
```

### نکات مهم
- `ChatOllama` در عمل جایگزین `ChatOpenAI` است؛ برای مهاجرت به ابر فقط همین کلاس را عوض کن.
- خروجی ساختارمند با مدل‌های ۷–۸B گاهی JSON خراب می‌دهد؛ `temperature=0` و مدل‌های قوی‌تر (۱۴B+) کمک می‌کند.
- LangChain برای «سیم‌کشی» است، نه برای اجرای مدل؛ مدل همیشه با Ollama/transformers/vLLM اجرا می‌شود.

---

## 🧩 ترکیب سه منبع در عمل

```text
┌────────────────┐     ┌──────────────┐     ┌──────────────────┐
│ Hugging Face   │────▶│    Ollama    │────▶│    LangChain     │
│ (پیدا/دانلود)  │     │ (اجرا + API) │     │ (اپ، RAG، ایجنت) │
└────────────────┘     └──────────────┘     └──────────────────┘
   کدام مدل؟            روی سخت‌افزار من     محصول نهایی
```

۱. با `hf_search.py` یا سایت Hugging Face مدل مناسب لایسنس/سایز را پیدا کن.
۲. با `ollama pull` (یا `ollama run hf.co/<repo>` برای مخزن دلخواه) اجرا و کیفیتش را بسنج.
۳. با LangChain آن را به سرویس خودت وصل کن (RAG روی مستندات، JSON ساختارمند، ابزارها).

---

## 💻 کدام مدل برای کدام سخت‌افزار؟

| رم / VRAM | مدل پیشنهادی (نمونه) | تجربه |
|-----------|----------------------|-------|
| ۸ گیگ رم، بدون GPU | `qwen3:4b`, `phi4-mini`, `gemma3:4b` | چت سبک، ترجمه، خلاصه‌سازی |
| ۱۶ گیگ رم / Mac 16GB | `qwen3:8b`, `llama3.2` | چت روزمره، کدنویسی ساده |
| ۸–۱۲ گیگ VRAM | `qwen3:8b`, `deepseek-r1:8b` | سرعت خوب، استدلال متوسط |
| ۲۴ گیگ VRAM | `qwen3:14b`–`32b` (کوانتایز) | کیفیت نزدیک به مدل‌های تجاری |
| چند GPU / سرور | `vLLM` + مدل‌های بزرگ‌تر | سرویس‌دهی چندکاربره |

> عددهای دقیق به کوانتایز (`q4_K_M` رایج‌ترین) و طول کانتکست بستگی دارد. قبل از دانلود، حجم را چک کن.

---

## 🛠 عیب‌یابی خطاهای رایج

| خطا | علت | راه‌حل |
|-----|------|--------|
| `connection refused` روی `11434` | سرور Ollama بالا نیست | `ollama serve` یا بازکردن اپ |
| `model not found` | مدل دانلود نشده | `ollama pull <model>` |
| پاسخ بسیار کند | مدل روی CPU اجرا می‌شود | مدل کوچک‌تر یا کوانتایز `q4` را امتحان کن |
| `CUDA out of memory` | مدل بزرگ‌تر از VRAM | مدل کوچک‌تر، `num_ctx` کمتر، یا `device_map="auto"` |
| `401` در Hugging Face | مدل gated و لاگین نشده | `hf auth login` یا `HF_TOKEN` |
| دانلود نیمه‌کاره/قطع | فیلترینگ یا حجم زیاد | `HF_HUB_ENABLE_HF_TRANSFER=1` و اجرای دوباره (از کش ادامه می‌دهد) |
| JSON خراب در خروجی ساختارمند | مدل کوچک | `temperature=0`، مدل بزرگ‌تر، یا `with_structured_output` + retry |

---

## ⚖️ نکته‌ی لایسنس (مهم برای استفاده‌ی تجاری)

- **Apache 2.0 / MIT** → امن‌ترین گزینه‌ها (اکثر مدل‌های Qwen، Mistral، DeepSeek، Phi). Apache 2.0 مجوز صریح پتنت هم دارد.
- **Llama Community License** → رایگان تا سقف کاربران ماهانه؛ برای شرکت‌های بزرگ نیاز به بررسی حقوقی.
- **Gemma / Gemma-like** → شرایط استفاده‌ی جداگانه دارد؛ متن لایسنس را بخوان.
- خودِ **Ollama، LangChain، llama.cpp** لایسنس MIT دارند → استفاده و تغییرشان آزاد است.

---

## 🔁 منابع جایگزین (اگر به دردسر افتادی)

| ابزار | چرا سراغش بروی |
|-------|-----------------|
| **llama.cpp** | کنترل کامل روی کوانتایز، اجرا روی CPU، `llama-server` با API سازگار با OpenAI |
| **vLLM** | سرویس‌دهی پرسرعت چندکاربره روی GPU |
| **LM Studio / GPT4All** | رابط گرافیکی بدون ترمینال |
| **Open WebUI** | رابط چت شبیه ChatGPT روی Ollama: `docker run -d -p 3000:8080 ghcr.io/open-webui/open-webui:main` |
| **Dify / n8n** | ساخت اپ و ایجنت بدون کد روی همین مدل‌ها |

---

## 📂 فایل‌های آماده در این ریپو

| فایل | کار |
|------|-----|
| [`examples/ollama_chat.py`](../examples/ollama_chat.py) | چت با مدل محلی از طریق API سازگار با OpenAI (بدون وابستگی) |
| [`examples/hf_search.py`](../examples/hf_search.py) | جست‌وجوی مدل/دیتاست در Hugging Face |
| [`examples/langchain_rag.py`](../examples/langchain_rag.py) | RAG محلی روی یک فایل متنی |

اجرای سریع:

```bash
python3 examples/ollama_chat.py --stream "سلام"
python3 examples/hf_search.py "persian text generation"
python3 examples/langchain_rag.py README.md "این پروژه چه ویژگی‌هایی دارد؟"
```

---

*آخرین به‌روزرسانی: نوامبر ۲۰۲۶ — دستورها و نسخه‌ها با `huggingface_hub 2.x`، `transformers 5.x`، `langchain-ollama 1.x` و Ollama جدید تست شده‌اند.*
