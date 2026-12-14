#!/usr/bin/env python3
"""
بازیابی متن (RAG سبک) — کاملاً آفلاین، بدون embedding و بدون وابستگی.

روش: تکه‌تکه‌کردن متن → بردار TF-IDF → شباهت کسینوسی → انتخاب مرتبط‌ترین تکه‌ها.
برای اسناد فارسی، نرمال‌سازی (ی/ک عربی، اعراب، نیم‌فاصله) انجام می‌شود.
"""

from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = set(
    """
    و در به از که این آن است هست بود شد می را با برای بر تا هم یا اگر اما ولی پس چه چی کی
    کجا چگونه چند شود شوند کرده کرد کردن دارد دارند داشت داشتند نیست نبود یک دو سه ما شما
    او آنها ایشان خود این‌که همان همان‌که خیلی بسیار باید نباید بتوان مثل نظیر درباره روی
    زیر بین طریق طریقِ ضمن همچنین دیگر دیگران همه هیچ آنچه آن‌ها وی نیز تنها فقط آیا
    """.split()
)

_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
_WORD = re.compile(r"[0-9a-zA-Z\u0621-\u064A\u200c]+")


def normalize(text: str) -> str:
    text = _DIACRITICS.sub("", text)
    text = (text.replace("ي", "ی").replace("ك", "ک").replace("ۀ", "ه")
                .replace("أ", "ا").replace("إ", "ا").replace("ٱ", "ا"))
    return text.replace("\u200c", " ")


def tokens(text: str) -> list[str]:
    out = []
    for word in _WORD.findall(normalize(text).lower()):
        if len(word) < 2 or word in STOPWORDS:
            continue
        out.append(word)
    return out


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?؟…])\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 12]


def chunk_text(text: str, max_chars: int = 700, overlap: int = 120) -> list[str]:
    """متن را به تکه‌های هم‌پوشان می‌شکند تا بازیابی دقیق‌تر شود."""
    text = normalize(text).replace("\r\n", "\n").strip()
    if not text:
        return []
    chunks, buf, size = [], [], 0
    for para in re.split(r"\n\s*\n", text):
        para = re.sub(r"[ \t]+", " ", para).strip()
        if not para:
            continue
        if size + len(para) <= max_chars:
            buf.append(para)
            size += len(para)
        else:
            if buf:
                chunks.append("\n".join(buf))
            if len(para) <= max_chars:
                buf, size = [para], len(para)
            else:
                start = 0
                while start < len(para):
                    chunks.append(para[start:start + max_chars])
                    start += max_chars - overlap
                buf, size = [], 0
    if buf:
        chunks.append("\n".join(buf))

    # هم‌پوشانی سبک: دم تکه‌ی قبلی به تکه‌ی بعدی
    merged = []
    for i, ch in enumerate(chunks):
        if i and overlap:
            ch = chunks[i - 1][-overlap:] + "\n" + ch
        merged.append(ch.strip())
    return merged


def build_index(chunks: list[str]) -> dict:
    docs = [Counter(tokens(c)) for c in chunks]
    df: Counter = Counter()
    for doc in docs:
        df.update(set(doc))
    n = max(len(docs), 1)
    idf = {term: math.log((n + 1) / (freq + 1)) + 1.0 for term, freq in df.items()}

    vectors = []
    for doc in docs:
        vec = {term: (1 + math.log(tf)) * idf.get(term, 1.0) for term, tf in doc.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vectors.append({t: v / norm for t, v in vec.items()})
    return {"chunks": chunks, "vectors": vectors, "idf": idf, "n": n}


def search(index: dict, query: str, k: int = 4) -> list[tuple[float, str]]:
    q_tokens = tokens(query)
    if not q_tokens:
        return []
    q = Counter(q_tokens)
    qvec = {t: (1 + math.log(c)) * index["idf"].get(t, 1.0) for t, c in q.items()}
    norm = math.sqrt(sum(v * v for v in qvec.values())) or 1.0
    qvec = {t: v / norm for t, v in qvec.items()}

    scored = []
    for vec, chunk in zip(index["vectors"], index["chunks"]):
        score = sum(weight * vec.get(term, 0.0) for term, weight in qvec.items())
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:k]


_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa_num(value, digits: int = 2) -> str:
    return f"{value:.{digits}f}".translate(_FA_DIGITS)


def extractive_answer(query: str, hits: list[tuple[float, str]]) -> str:
    """پاسخ آفلاین: مرتبط‌ترین جمله‌ها از متن مشتری، با ارجاع به تکه."""
    q_terms = set(tokens(query))
    picked: list[tuple[float, int, str]] = []
    for idx, (_score, chunk) in enumerate(hits, start=1):
        for sent in split_sentences(chunk):
            overlap = len(q_terms & set(tokens(sent)))
            if overlap:
                picked.append((overlap / (len(q_terms) or 1), idx, sent.replace("\n", " ")))
    picked.sort(key=lambda trio: trio[0], reverse=True)
    top = picked[:4]

    if not top:
        return (
            "در متن ارائه‌شده جمله‌ی مرتبطی با این پرسش پیدا نشد.\n"
            "پیشنهاد: پرسش را با کلمات خودِ سند بنویس، یا متن بیشتری اضافه کن."
        )

    lines = ["**پاسخ (استخراجی از سند شما):**", ""]
    for _score, idx, sent in top:
        lines.append(f"- {sent} [منبع {str(idx).translate(_FA_DIGITS)}]")
    lines += ["", "**منابع:**"]
    for idx, (score, chunk) in enumerate(hits, start=1):
        excerpt = chunk.replace("\n", " ")[:160].strip()
        lines.append(f"{str(idx).translate(_FA_DIGITS)}. (امتیاز {fa_num(score)}) …{excerpt}…")
    return "\n".join(lines)


def context_block(hits: list[tuple[float, str]], limit_chars: int = 6000) -> str:
    out, used = [], 0
    for idx, (_score, chunk) in enumerate(hits, start=1):
        piece = f"[منبع {idx}]\n{chunk.strip()}\n"
        if used + len(piece) > limit_chars:
            break
        out.append(piece)
        used += len(piece)
    return "\n".join(out)
