"""Terminalden soru sorma:  openfiqh "iğne orucu bozar mı"  (soru verilmezse art arda sorulur)."""

import argparse
import math
import re
import sys
import textwrap

from .client import OpenFiqh
from .core.normalize import normalize

# Soru kalıbında geçen, konuyu belirtmeyen kelimeler.
_STOP = {normalize(w) for w in (
    "mi mı mu mü midir mıdır mudur müdür miyim mıyım muyum müyüm mıdırlar ne neden nasıl nedir hangi kaç "
    "bir bu şu o ve veya ile için de da ki ise gibi göre olan olarak olur olurmu eder etmek yapmak "
    "caiz caizdir hükmü hüküm dinen dini islamda günah gerekir lazım var yok ben benim kimse kişi kişinin "
    "şey hakkında acaba kadar km kilometre").split()}
THRESHOLD = 0.6   # sorudaki anlamlı kelimelerin ağırlıkça en az bu kadarı eşleşmeli


def _words(text):
    return re.findall(r"\w+", normalize(text))


def _keywords(text):
    return [w for w in dict.fromkeys(_words(text)) if w not in _STOP and len(w) > 1]


def _same(word, other):
    """Türkçe ekler için: 'orucu' ~ 'oruç', 'zekatı' ~ 'zekat'."""
    if word == other:
        return True
    n = max(4, min(len(word), len(other)) - 1)
    return len(word) >= n and len(other) >= n and word[:n] == other[:n]


def rank(query, fatwas, limit=4):
    """(puan, fetva) çiftleri, en yakın soru önce. Puanı eşiğin altında kalan verilmez."""
    keys = _keywords(query)
    if not keys:
        return []
    docs = [(set(_words(f["question"])), f) for f in fatwas]
    weight = {}
    for k in keys:
        found = sum(any(_same(k, w) for w in words) for words, _ in docs)
        weight[k] = math.log((len(docs) + 1) / (found + 1)) + 1   # az geçen kelime daha belirleyici
    total = sum(weight.values())
    hits = []
    for words, fatwa in docs:
        matched = [k for k in keys if any(_same(k, w) for w in words)]
        score = sum(weight[k] for k in matched) / total
        if score >= THRESHOLD:
            exact = sum(k in words for k in matched)
            hits.append(((score, exact, -len(words)), fatwa))
    hits.sort(key=lambda h: h[0], reverse=True)
    return [(key[0], fatwa) for key, fatwa in hits[:limit]]


def _wrap(text):
    return "\n".join(textwrap.fill(line, 90) for line in text.split("\n"))


def show(fatwa, exact=True):
    print(f"\nBulunan soru: {fatwa['question']}")
    if not exact:
        print("DİKKAT: tam eşleşme değil. Bulunan sorunun sizinkiyle aynı olduğunu kontrol edin.")
    print()
    print(_wrap(fatwa.get("answer") or fatwa.get("short_answer") or ""))
    print(f"\nKaynak: {fatwa['source']} ({fatwa['date']})\n{fatwa['url']}")


def ask(query, fatwas):
    hits = rank(query, fatwas)
    if not hits:
        print("Bu soruya uygun bir fetva bulunamadı. Daha kısa, anahtar kelimelerle deneyin.")
        return []
    show(hits[0][1], exact=hits[0][0] == 1)
    return [fatwa for _, fatwa in hits[1:]]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="openfiqh", description="Diyanet fetvalarında soru arar.")
    parser.add_argument("soru", nargs="*", help="soru; boş bırakılırsa art arda sorulur")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    fatwas = OpenFiqh("tr").search_fatwas("")

    if args.soru:
        others = ask(" ".join(args.soru), fatwas)
        if others:
            print("\nBenzer sorular:\n" + "\n".join(f"  - {f['question']}" for f in others))
        return 0

    print("Sorunuzu yazın (çıkmak için boş bırakıp Enter).")
    others = []
    while True:
        try:
            line = input("\nSoru> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            return 0
        if line.isdigit() and 0 < int(line) <= len(others):
            show(others[int(line) - 1])
            continue
        others = ask(line, fatwas)
        if others:
            print("\nBenzer sorular (görmek için numarasını yazın):")
            print("\n".join(f"  {i}. {f['question']}" for i, f in enumerate(others, 1)))


if __name__ == "__main__":
    sys.exit(main())
