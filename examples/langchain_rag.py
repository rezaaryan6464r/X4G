#!/usr/bin/env python3
"""
RAG کوچک و بدون دیتابیس برداری: LangChain + Ollama (کاملاً محلی).

نصب:
    pip install langchain-ollama langchain-core
    ollama pull qwen3:8b
    ollama pull nomic-embed-text      # مدل امبدینگ

اجرا:
    python3 examples/langchain_rag.py README.md "این پروژه چه ویژگی‌هایی دارد؟"

نکته: برای پروژه‌های واقعی از یک Vector Store (Chroma/FAISS/pgvector) استفاده کنید؛
اینجا برای ساده و قابل‌اجرا بودن، شباهت کسینوسی در حافظه حساب می‌شود.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

try:
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_ollama import ChatOllama, OllamaEmbeddings
except ImportError:
    sys.exit("وابستگی‌ها نصب نیستند:\n    pip install langchain-ollama langchain-core")

PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "فقط بر اساس «متن مرجع» پاسخ بده. اگر پاسخ در متن نبود، صریح بگو «در سند پیدا نشد». "
            "پاسخ را فارسی و کوتاه بنویس.",
        ),
        ("human", "متن مرجع:\n{context}\n\nپرسش: {question}"),
    ]
)


def chunk_text(text: str, size: int = 800, overlap: int = 120) -> list[str]:
    """تقسیم متن به تکه‌های هم‌پوشان."""
    text = " ".join(text.split())
    if len(text) <= size:
        return [text] if text else []
    step = max(1, size - overlap)
    return [text[i : i + size] for i in range(0, len(text), step) if text[i : i + size].strip()]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG ساده روی یک فایل متنی با Ollama")
    parser.add_argument("file")
    parser.add_argument("question")
    parser.add_argument("--chat-model", default="qwen3:8b")
    parser.add_argument("--embed-model", default="nomic-embed-text")
    parser.add_argument("--top-k", type=int, default=4)
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        sys.exit(f"فایل پیدا نشد: {path}")

    chunks = chunk_text(path.read_text(encoding="utf-8", errors="replace"))
    if not chunks:
        sys.exit("فایل خالی است.")

    print(f"[i] {len(chunks)} تکه از {path.name} ساخته شد؛ در حال امبد کردن...", file=sys.stderr)
    embedder = OllamaEmbeddings(model=args.embed_model, base_url="http://localhost:11434")
    try:
        vectors = embedder.embed_documents(chunks)
        q_vec = embedder.embed_query(args.question)
    except Exception as exc:  # noqa: BLE001 - پیام راهنمای فارسی برای خطای اتصال/مدل
        sys.exit(
            f"[!] امبد کردن ناموفق بود: {exc}\n"
            "    بررسی کنید: ollama serve  و  ollama pull " + args.embed_model
        )

    ranked = sorted(zip(chunks, vectors), key=lambda pair: cosine(q_vec, pair[1]), reverse=True)
    context = "\n\n---\n\n".join(chunk for chunk, _ in ranked[: args.top_k])

    llm = ChatOllama(model=args.chat_model, base_url="http://localhost:11434", temperature=0)
    chain = PROMPT | llm | StrOutputParser()

    print("[i] پاسخ:", file=sys.stderr)
    for token in chain.stream({"context": context, "question": args.question}):
        print(token, end="", flush=True)
    print()


if __name__ == "__main__":
    main()
