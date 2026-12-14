#!/usr/bin/env python3
"""
کاتالوگ سرویس‌ها + قیمت‌گذاری.

هر سرویس: شناسه، عنوان فارسی، واحد فروش، قیمت (تومان/دلار)، هزینه‌ی کردیت،
پرامپت مدل، و یک سازنده‌ی خروجی آفلاین.

قیمت‌ها فقط «پیشنهاد شروع» هستند؛ در همین فایل عوضشان کن.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

import rag

SYSTEM_FA = (
    "تو یک دستیار حرفه‌ای تولید محتوا و تحلیل متن فارسی هستی. "
    "پاسخ را دقیق، ساختارمند و آماده‌ی تحویل به مشتری بنویس. "
    "از ادعای بی‌مدرک، آمار ساختگی و وعده‌ی قطعی پرهیز کن. "
    "خروجی را با Markdown تمیز بده و از مقدمه‌چینی اضافه خودداری کن."
)


@dataclass(frozen=True)
class Service:
    id: str
    title: str
    tagline: str
    unit: str
    price_toman: int
    price_usd: float
    credits: int
    needs_context: bool = False


SERVICES: dict[str, Service] = {
    s.id: s
    for s in [
        Service("blog", "مقاله و پست بلاگ", "مقاله‌ی سئوشده با ساختار H2 و CTA", "مقاله", 450_000, 9.0, 5),
        Service("social", "بسته‌ی شبکه‌های اجتماعی", "یک محتوا → تلگرام، اینستاگرام، لینکدین، X", "بسته", 250_000, 5.0, 3),
        Service("seo", "سئوی صفحه", "عنوان، متادیسکریپشن، کلمات کلیدی، FAQ", "صفحه", 200_000, 4.0, 3),
        Service("rag", "پرسش از اسناد مشتری", "پاسخ مستند از روی فایل/متن خودِ مشتری", "پرسش", 90_000, 1.9, 2, True),
        Service("extract", "استخراج داده به JSON", "فاکتور/سرنخ فروش/رزومه → JSON تمیز", "سند", 150_000, 3.0, 2),
        Service("email", "ایمیل فروش و پروپوزال", "ایمیل سرد، پیگیری و پیشنهاد قیمت", "ایمیل", 120_000, 2.5, 2),
    ]
}

PACK_DISCOUNTS = [(20, 0.25), (10, 0.18), (5, 0.10)]  # (تعداد, درصد تخفیف)


# ---------------------------------------------------------------- ابزار متن

def _topic(text: str) -> str:
    text = " ".join(text.split())
    first = re.split(r"[.!?؟…\n]", text)[0].strip()
    return (first or text)[:90]


def _keywords(text: str, limit: int = 8) -> list[str]:
    counts = {}
    for tok in rag.tokens(text):
        counts[tok] = counts.get(tok, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0])))
    return [word for word, _ in ranked[:limit]] or ["موضوع شما"]


# ------------------------------------------------------- خروجی‌های آفلاین

def _offline_blog(text: str, params: dict) -> str:
    topic = params.get("topic") or _topic(text)
    keys = _keywords(text)
    tone = params.get("tone", "حرفه‌ای و ساده")
    sections = [
        f"## مقدمه\n{topic} این روزها برای مخاطب فارسی‌زبان اهمیت بیشتری پیدا کرده است. "
        "در این مقاله با زبانی ساده توضیح می‌دهیم چه چیزی مهم است و از کجا شروع کنیم. "
        "`[یک آمار یا مثال واقعی از تجربه‌ی خودت اینجا اضافه کن]`",
    ]
    for i, key in enumerate(keys[:4], start=1):
        sections.append(
            f"## {i}. {key}\n"
            f"- چرا «{key}» مهم است؟ یک جمله‌ی مستقیم و بدون کلیشه بنویس.\n"
            f"- یک مثال قابل اجرا برای خواننده بده (زمان + هزینه + نتیجه).\n"
            f"- یک اشتباه رایج و راه دوری از آن را نام ببر.\n"
            f"`[عدد/نمودار/نقل‌قول مرتبط با {key}]`"
        )
    sections.append(
        "## جمع‌بندی\n"
        "سه نکته‌ای که خواننده باید با آن‌ها از این صفحه خارج شود:\n"
        "1. …\n2. …\n3. …\n\n"
        "## قدم بعدی\n"
        "اگر می‌خواهی این کار برایت انجام شود، همین حالا پیام بده و موضوعت را بفرست. "
        "اولین مشاوره رایگان است."
    )
    head = (
        f"# {topic}\n\n"
        f"> پیش‌نویس آفلاین — لحن هدف: {tone} | کلمات کلیدی: {', '.join(keys[:5])}\n\n"
    )
    return head + "\n\n".join(sections) + (
        "\n\n---\n**چک‌لیست قبل از تحویل:** تیتر جذاب‌تر • یک داده‌ی واقعی در هر بخش • "
        "لینک داخلی به دو صفحه‌ی مرتبط • متادیسکریپشن زیر ۱۵۵ کاراکتر."
    )


def _offline_social(text: str, params: dict) -> str:
    topic = params.get("topic") or _topic(text)
    keys = _keywords(text)
    tags = " ".join("#" + k.replace(" ", "_") for k in keys[:6])
    return f"""# بسته‌ی محتوای «{topic}»
> پیش‌نویس آفلاین

## تلگرام (پست اصلی)
🎯 **{topic}**
{keys[0] if keys else ''} را جدی بگیر — دلیلش این است: `[دلیل مشخص در یک جمله]`

سه نکته‌ای که خودم تجربه کردم:
۱) … ۲) … ۳) …

📎 جزئیات کامل در پست بعدی.

## اینستاگرام (کپشن)
{keys[0].title() if keys else ''} بدون پیچیدگی:
• قدم اول: …
• قدم دوم: …
• نتیجه: …

ذخیره کن تا بعداً استفاده کنی 🔖
{tags}

## لینکدین (لحن حرفه‌ای)
{topic} — در سه سال گذشته چیز زیادی عوض نشده، جز انتظار مشتری.
آنچه در پروژه‌ها یاد گرفتم:
• {keys[1] if len(keys) > 1 else 'نکته اول'} — با یک مثال واقعی.
• {keys[2] if len(keys) > 2 else 'نکته دوم'} — چه چیزی جواب داد، چه چیزی نه.
نظر تو چیست؟

## X / توییتر (ترد ۴ توییتی)
۱/ {topic} — یک رشته کوتاه 🧵
۲/ بزرگ‌ترین اشتباه: …
۳/ کاری که واقعاً جواب داد: …
۴/ اگر برایت مفید بود، ذخیره کن.

---
**هشتگ پیشنهادی:** {tags}
**CTA:** «برای سفارش همین بسته پیام بده»"""


def _offline_seo(text: str, params: dict) -> str:
    topic = params.get("topic") or _topic(text)
    keys = _keywords(text)
    core = keys[0] if keys else "موضوع"
    titles = [
        f"{topic} | راهنمای کامل و کاربردی",
        f"{core.title()} چیست و چطور شروع کنیم؟ (۱۴۰۴)",
        f"۷ نکته‌ی مهم درباره‌ی {core} که کسی نمی‌گوید",
        f"راهنمای گام‌به‌گام {topic} برای تازه‌کارها",
        f"{topic} — چک‌لیست اجرایی + نمونه",
    ]
    meta = (f"{topic}: آموزش گام‌به‌گام، نکات کاربردی و چک‌لیست اجرایی. "
            "همه چیز در یک صفحه، بدون پیچیدگی.")[:155]
    faq = [
        (f"{topic} چقدر زمان می‌برد؟", "`[بازه‌ی واقعی + عواملی که زمان را تغییر می‌دهد]`"),
        (f"هزینه‌ی {topic} چقدر است؟", "`[سه بازه‌ی قیمتی + چه چیزی قیمت را جابه‌جا می‌کند]`"),
        (f"برای شروع چه چیزی لازم است؟", "`[ابزار/مدرک/پیش‌نیاز حداقلی]`"),
    ]
    return f"""# بسته‌ی سئو — {topic}
> پیش‌نویس آفلاین

## عنوان (۵ گزینه)
{chr(10).join(f"{i}. {t} ({len(t)} کاراکتر)" for i, t in enumerate(titles, 1))}

## متادیسکریپشن
{meta}
({len(meta)} کاراکتر — هدف: ۱۲۰ تا ۱۵۵)

## کلمات کلیدی
- اصلی: **{core}**
- فرعی: {", ".join(keys[1:8]) or "…"}
- لانگ‌تیل پیشنهادی:
  - «{core} برای کسب‌وکار کوچک»
  - «هزینه {core} ۱۴۰۴»
  - «آموزش {core} از صفر»

## ساختار پیشنهادی صفحه
H2: {core} چیست
H2: چرا اهمیت دارد
H2: مراحل اجرا (H3 برای هر مرحله)
H2: اشتباهات رایج
H2: سؤالات متداول

## سؤالات متداول (برای FAQ Schema)
{chr(10).join(f"**{q}**{chr(10)}A: {a}{chr(10)}" for q, a in faq)}
## لینک‌سازی داخلی
دو صفحه‌ی مرتبط در سایت را انتخاب کن و با انکرتکست «{core}» و «راهنمای {keys[1] if len(keys) > 1 else 'مرتبط'}» لینک بده."""


def _offline_extract(text: str, params: dict) -> str:
    def uniq(items):
        seen, out = set(), []
        for i in items:
            if i not in seen:
                seen.add(i)
                out.append(i)
        return out

    def biggest_number(line: str) -> str | None:
        """بلندترین رشته‌ی عددی خط = محتمل‌ترین مبلغ (شماره سند و تلفن را رد می‌کند)."""
        groups = re.findall(r"\d[\d,٫٬.]*", line)
        groups = [g for g in groups if not re.fullmatch(r"0?\d{2,3}[- ]\d{4}", g)]
        if not groups:
            return None
        best = max(groups, key=lambda g: len(re.sub(r"\D", "", g)))
        return best if len(re.sub(r"\D", "", best)) >= 4 else None

    lines = [l.strip(" -•*\t") for l in text.splitlines() if l.strip()]
    emails = uniq(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text))
    phones = uniq(re.findall(
        r"(?:\+?98|0)9\d{9}|[0۰]\d{2}[- ]?\d{4}[- ]?\d{4}|\+?98\d{10}"
        r"|0\d{3}[- ]?\d{3}[- ]?\d{4}", text))
    amounts = uniq(re.findall(r"\d[\d,٫٬.]*\s*(?:تومان|تومن|ریال|دلار|یورو|USD|EUR|IRR)", text))
    dates = uniq(re.findall(
        r"\d{4}[/-]\d{1,2}[/-]\d{1,2}"
        r"|\d{1,2}\s+(?:فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند)(?:\s+\d{4})?",
        text,
    ))

    party = None
    for line in lines:
        m = re.match(r"(?:مشتری|خریدار|طرف قرارداد|به نام|نام)\s*[:：]\s*(.+)", line)
        if m:
            party = m.group(1).strip()
            break

    doc_no = None
    m = re.search(r"(?:فاکتور|پیش‌فاکتور|قرارداد|سند|شماره)\s*(?:شماره)?\s*[:：]?\s*(\d{2,})", text)
    if m:
        doc_no = m.group(1)

    items = []
    for line in lines:
        if re.search(r"(فاکتور|جمع|مالیات|تلفن|تماس|موبایل|ایمیل|آدرس|تاریخ|@)", line):
            continue
        if re.search(r"(?:\+?98|0)9\d{9}|[0۰]\d{2}[- ]?\d{4}[- ]?\d{4}", line):
            continue
        monto = biggest_number(line)
        if monto and re.search(r"تومان|ریال|دلار|یورو|USD", line) is None and len(line) > 80:
            continue
        if monto:
            desc = re.sub(r"\d[\d,٫٬.]*", "", line)
            desc = re.sub(r"\b(تومان|تومن|ریال|دلار|یورو|USD|EUR)\b", "", desc).strip(" -:،.\t")
            items.append({"شرح": desc[:120] or line[:120], "مبلغ": monto})

    result = {
        "نوع_سند": "فاکتور/پیش‌نویس مالی" if amounts else "متن آزاد",
        "شماره_سند": doc_no,
        "طرف_حساب": party,
        "ایمیل": emails,
        "تلفن": phones,
        "مبالغ": amounts,
        "تاریخ‌ها": dates,
        "اقلام": items[:12],
        "خلاصه": (_topic(text) if text.strip() else None),
    }
    return (
        "```json\n" + json.dumps(result, ensure_ascii=False, indent=2) + "\n```\n\n"
        "> پیش‌نویس آفلاین: فیلدها با الگوی متنی استخراج شده‌اند. "
        "برای دقت بالاتر (مالیات، شرایط پرداخت، نام کامل طرفین) مدل را وصل کن."
    )


def _offline_email(text: str, params: dict) -> str:
    topic = params.get("topic") or _topic(text)
    keys = _keywords(text)
    name = params.get("name", "`[نام مخاطب]`")
    return f"""# پیش‌نویس ایمیل — {topic}
> پیش‌نویس آفلاین

## موضوع (۳ گزینه)
1. سؤال کوتاه درباره‌ی {keys[0] if keys else topic}
2. یک ایده برای {topic} که شاید به کارتان بیاید
3. {keys[0].title() if keys else topic} — نمونه‌کار + قیمت

## متن
سلام {name} عزیز،

{topic} را دیدم و یک نکته به ذهنم رسید که فکر می‌کنم برایتان ارزش دارد:
`[مشاهده‌ی مشخص و غیرکلیشه درباره‌ی کسب‌وکار او]`

کاری که برای مشتری‌های مشابه انجام داده‌ام:
• `[نتیجه‌ی قابل اندازه‌گیری + بازه‌ی زمانی]`
• `[نمونه‌کار با لینک]`

اگر مفید بود، ۱۵ دقیقه صحبت کنیم؟ پیشنهادم این است:
`[اسلات پیشنهادی]` — یا هر زمانی که برایتان بهتر است.

با احترام،
`[نام]` | `[تلفن/تلگرام]` | `[لینک نمونه‌کار]`

P.S. اگر الان وقتش نیست، بگویید تا ماه بعد مزاحم نشوم.

---
**پیگیری ۱ (۳ روز بعد):** «سلام، فقط یک یادآوری کوچک — همان ایده‌ی {keys[0] if keys else topic} را دیدید؟»
**پیگیری ۲ (۷ روز بعد):** «آخرین پیام از طرف من؛ اگر بعداً خواستید، همین ایمیل را جواب دهید.»"""


OFFLINE_BUILDERS = {
    "blog": _offline_blog,
    "social": _offline_social,
    "seo": _offline_seo,
    "rag": None,  # در services.run جداگانه هندل می‌شود
    "extract": _offline_extract,
    "email": _offline_email,
}


# ------------------------------------------------------------------ پرامپت‌ها

def build_prompt(service_id: str, text: str, params: dict) -> str:
    topic = params.get("topic") or _topic(text)
    tone = params.get("tone", "حرفه‌ای و روان")
    audience = params.get("audience", "کسب‌وکارهای کوچک فارسی‌زبان")
    lang = params.get("lang", "fa")

    if service_id == "blog":
        return (f"موضوع: {topic}\nمخاطب: {audience}\nلحن: {tone}\nزبان خروجی: {lang}\n"
                f"یک مقاله‌ی ۶۰۰ تا ۹۰۰ کلمه‌ای بنویس: عنوان H1، ۴ تا ۵ بخش H2، "
                f"هر بخش ورودی با مثال عینی، یک چک‌لیست، و CTA پایانی. "
                f"اطلاعات خام/بریف مشتری:\n<<<\n{text}\n>>>")
    if service_id == "social":
        return (f"موضوع: {topic}\nمخاطب: {audience}\nلحن: {tone}\n"
                f"از متن زیر یک بسته‌ی کامل بساز: پست تلگرام، کپشن اینستاگرام (با هشتگ)، "
                f"پست لینکدین، و ترد ۴ توییتی. برای هر کدام CTA بنویس.\n<<<\n{text}\n>>>")
    if service_id == "seo":
        keyword = params.get("keyword") or topic
        return (f"کلمه‌ی کلیدی هدف: {keyword}\n"
                "خروجی: ۵ عنوان (با طول کاراکتر)، متادیسکریپشن ۱۲۰–۱۵۵ کاراکتری، "
                "۸ کلمه کلیدی فرعی، ۳ لانگ‌تیل، ساختار H2/H3 صفحه، "
                "۳ سؤال متداول با پاسخ، و پیشنهاد لینک داخلی.\n"
                f"محتوای فعلی صفحه:\n<<<\n{text}\n>>>")
    if service_id == "extract":
        schema = params.get("schema") or "نوع سند، نام طرفین، مبالغ، تاریخ‌ها، اقلام و خلاصه"
        return ("متن را به JSON معتبر تبدیل کن. هیچ کلیدی را حذف نکن؛ اگر مقداری نبود null بگذار. "
                f"ساختار مورد انتظار: {schema}\n"
                "فقط JSON در بلوک ```json برگردان.\n"
                f"متن:\n<<<\n{text}\n>>>")
    if service_id == "email":
        name = params.get("name", "مخاطب")
        offer = params.get("offer", "خدمات تولید محتوا/اتوماسیون با هوش مصنوعی")
        return (f"مخاطب: {name}\nپیشنهاد: {offer}\nلحن: {tone}\n"
                "سه گزینه‌ی موضوع ایمیل، متن ایمیل کوتاه (زیر ۱۵۰ کلمه)، دو ایمیل پیگیری، "
                "و یک P.S. مؤدبانه بنویس. از کلیشه‌ی «امیدوارم خوب باشید» استفاده نکن.\n"
                f"زمینه:\n<<<\n{text}\n>>>")
    raise KeyError(service_id)


def quote(items: list[dict]) -> dict:
    """پیش‌فاکتور: [{service, qty}] → جمع، تخفیف پکیج، مبلغ نهایی."""
    rows, total = [], 0
    for row in items:
        svc = SERVICES.get(str(row.get("service", "")).strip())
        if not svc:
            continue
        qty = max(1, int(row.get("qty", 1) or 1))
        line = svc.price_toman * qty
        total += line
        rows.append({
            "service": svc.id, "title": svc.title, "unit": svc.unit,
            "qty": qty, "unit_toman": svc.price_toman, "line_toman": line,
            "unit_usd": svc.price_usd, "line_usd": round(svc.price_usd * qty, 2),
        })
    count = sum(r["qty"] for r in rows)
    pct = next((p for n, p in PACK_DISCOUNTS if count >= n), 0.0)
    discount = round(total * pct)
    return {
        "items": rows,
        "count": count,
        "subtotal_toman": total,
        "discount_pct": int(pct * 100),
        "discount_toman": discount,
        "total_toman": total - discount,
        "total_usd": round(sum(r["line_usd"] for r in rows) * (1 - pct), 2),
    }


def catalog() -> list[dict]:
    return [
        {
            "id": s.id, "title": s.title, "tagline": s.tagline, "unit": s.unit,
            "price_toman": s.price_toman, "price_usd": s.price_usd,
            "credits": s.credits, "needs_context": s.needs_context,
        }
        for s in SERVICES.values()
    ]
