#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 7. Сравнительный анализ КМП, Рабина–Карпа и Бойера–Мура — стартовая заготовка.

Заготовка — это каркас, а не решение: заполните все TODO самостоятельно
в соответствии с КИМ-07 и правилами использования генеративного ИИ
(docs/ai-verification.md).

Соглашения:
- каждая функция поиска возвращает пару (occurrences, comparisons):
  список ВСЕХ индексов вхождений шаблона (включая перекрывающиеся,
  по возрастанию) и число выполненных сравнений символов;
- пустой шаблон считаем не встречающимся: возвращаем ([], 0);
- таблицу плохого символа стройте словарём {символ: индекс}, а не списком
  на 256 позиций — тексты могут содержать произвольные символы Юникода.

Запуск: python lab07-substring-search-starter.py --variant N
"""
from __future__ import annotations

import argparse
import random
import statistics
import time
import matplotlib.pyplot as plt
# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска подстрок (реализуются вручную, без re и str.find
#    в основной части; str.find используется только в эталоне для сверки)
# ---------------------------------------------------------------------------


def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    occ, cmps = [], 0
    for i in range(n - m + 1):
        for j in range(m):
            cmps += 1
            if text[i + j] != pattern[j]:
                break
        else:
            occ.append(i)
    return occ, cmps



def prefix_function(pattern: str) -> list[int]:
    m = len(pattern)
    pi = [0] * m
    j = 0
    for i in range(1, m):
        while j > 0 and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi

def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    pi = prefix_function(pattern)
    occ, cmps, j = [], 0, 0
    for i in range(n):
        while True:
            cmps += 1
            if text[i] == pattern[j]:
                j += 1
                break
            if j == 0:
                break
            j = pi[j - 1]
        if j == m:
            occ.append(i - m + 1)
            j = pi[j - 1]
    return occ, cmps
def rabin_karp_search(text: str, pattern: str,
                      base: int = 256, mod: int = 1_000_000_007) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    occ, cmps = [], 0
    high = pow(base, m - 1, mod)
    p_hash = t_hash = 0
    for i in range(m):
        p_hash = (p_hash * base + ord(pattern[i])) % mod
        t_hash = (t_hash * base + ord(text[i])) % mod
    for i in range(n - m + 1):
        if p_hash == t_hash:
            for j in range(m):
                cmps += 1
                if text[i + j] != pattern[j]:
                    break
            else:
                occ.append(i)
        if i < n - m:
            t_hash = ((t_hash - ord(text[i]) * high) * base + ord(text[i + m])) % mod
    return occ, cmps


def bad_char_table(pattern: str) -> dict[str, int]:
    return {ch: i for i, ch in enumerate(pattern)}


def _good_suffix_table(pattern: str) -> list[int]:
    m = len(pattern)
    shift = [m] * (m + 1)
    border = [0] * (m + 1)
    i, j = m, m + 1
    border[i] = j
    while i > 0:
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shift[j] == m:
                shift[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j
    j = border[0]
    for i in range(m + 1):
        if shift[i] == m:
            shift[i] = j
        if i == j:
            j = border[j]
    return shift


def boyer_moore_search(text: str, pattern: str) -> tuple[list[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    bad = bad_char_table(pattern)
    good = _good_suffix_table(pattern)
    occ, cmps, s = [], 0, 0
    while s <= n - m:
        j = m - 1
        while j >= 0:
            cmps += 1
            if pattern[j] != text[s + j]:
                break
            j -= 1
        if j < 0:
            occ.append(s)
            s += good[0]
        else:
            bc_shift = j - bad.get(text[s + j], -1)
            gs_shift = good[j + 1]
            s += max(1, bc_shift, gs_shift)
    return occ, cmps


# ---------------------------------------------------------------------------
# 2. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------


def reference_occurrences(text: str, pattern: str) -> list[int]:
    """Эталон из стандартной библиотеки: все вхождения через str.find
    с шагом 1 (перекрывающиеся вхождения учитываются)."""
    if not pattern:
        return []
    result = []
    pos = text.find(pattern)
    while pos != -1:
        result.append(pos)
        pos = text.find(pattern, pos + 1)
    return result


def self_check() -> None:
    """Граничные и типовые случаи + сверка всех алгоритмов с эталоном."""
    # эталон сам по себе должен вести себя ожидаемо
    assert reference_occurrences("aaaa", "aa") == [0, 1, 2]
    assert reference_occurrences("abc", "abcd") == []

    # префикс-функция: классические примеры (проверьте вручную на бумаге)
    assert prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0]
    assert prefix_function("aabaaab") == [0, 1, 0, 1, 2, 2, 3]

    algorithms = [naive_search, kmp_search, rabin_karp_search, boyer_moore_search]
    for search in algorithms:
        name = search.__name__
        occ, _ = search("aaaa", "aa")
        assert occ == [0, 1, 2], f"{name}: перекрывающиеся вхождения теряются"
        occ, _ = search("abc", "abc")
        assert occ == [0], f"{name}: шаблон, равный тексту"
        occ, _ = search("abc", "abcd")
        assert occ == [], f"{name}: шаблон длиннее текста"
        occ, _ = search("", "a")
        assert occ == [], f"{name}: пустой текст"
        occ, _ = search("abc", "")
        assert occ == [], f"{name}: пустой шаблон (инвариант заготовки)"

    # сверка с эталоном на случайных строках над малым алфавитом:
    # короткий алфавит провоцирует и перекрытия, и коллизии хешей
    rng = random.Random(0)
    for _ in range(300):
        text = "".join(rng.choice("ab") for _ in range(rng.randint(1, 60)))
        pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 5)))
        expected = reference_occurrences(text, pattern)
        for search in algorithms:
            occ, comparisons = search(text, pattern)
            assert occ == expected, (
                f"{search.__name__}: text={text!r}, pattern={pattern!r}, "
                f"получено {occ}, ожидалось {expected}"
            )
            assert comparisons >= 0
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 3. Данные по варианту и бенчмарк (методика — docs/reproducibility.md;
#    полные наборы по варианту генерирует scripts/generate_data.py)
# ---------------------------------------------------------------------------

TEXT_SIZE = 100_000
PATTERN_LENGTHS = [4, 16, 64]
REPEATS = 5

# небольшой лексикон для естественно-подобного текста (частоты символов
# и длины слов ближе к обычному тексту, чем равномерный случайный шум)
LEXICON = [
    "data", "search", "pattern", "index", "hash", "log", "event", "system",
    "error", "server", "signal", "buffer", "stream", "packet", "record",
]


def make_small_alphabet_text(rng: random.Random, length: int) -> str:
    """Текст над малым алфавитом {a, b} — худший режим для наивного поиска."""
    return "".join(rng.choice("ab") for _ in range(length))


def make_natural_text(rng: random.Random, length: int) -> str:
    """Естественно-подобный текст: случайные слова лексикона через пробел."""
    words = []
    total = 0
    while total < length:
        word = rng.choice(LEXICON)
        words.append(word)
        total += len(word) + 1
    return " ".join(words)[:length]


def plant_pattern(rng: random.Random, text: str, pattern: str, count: int) -> str:
    """Вставить count гарантированных вхождений шаблона в копию текста."""
    chars = list(text)
    for _ in range(count):
        pos = rng.randrange(0, len(chars) - len(pattern) + 1)
        chars[pos:pos + len(pattern)] = pattern
    return "".join(chars)


def bench(search, text: str, pattern: str) -> float:
    """Медиана времени выполнения search(text, pattern) по REPEATS запускам."""
    search(text, pattern)  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        search(text, pattern)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int) -> None:
    rng = random.Random(seed)
    cases = [
        ("small", "малый алфавит", make_small_alphabet_text(rng, TEXT_SIZE)),
        ("natural", "естественно-подобный", make_natural_text(rng, TEXT_SIZE)),
    ]
    algs = [
        ("naive", naive_search),
        ("kmp", kmp_search),
        ("rk", rabin_karp_search),
        ("bm", boyer_moore_search),
    ]
    for tag, label, body in cases:
        history = {k: [] for k, _ in algs}
        for m in PATTERN_LENGTHS:
            pos = rng.randrange(0, len(body) - m + 1)
            pat = body[pos:pos + m]
            buf = plant_pattern(rng, body, pat, 5)
            print(f"\n{label}, |P|={m}")
            for k, fn in algs:
                hits, cnt = fn(buf, pat)
                sec = bench(fn, buf, pat)
                history[k].append((m, cnt, sec))
                print(f"  {k:<6} hits={len(hits):>4} cmp={cnt:>8} t={sec:.6f}s")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
        for k, rows in history.items():
            xs, ys_c, ys_t = zip(*rows)
            ax1.plot(xs, ys_c, marker="o", label=k)
            ax2.plot(xs, ys_t, marker="o", label=k)
        for ax, ttl in ((ax1, "Comparisons"), (ax2, "Time (s)")):
            ax.set_title(f"{tag}: {ttl}")
            ax.grid(True)
            ax.legend()
        fig.tight_layout()
        fig.savefig(f"bench_{tag}.png", dpi=150)
        plt.close(fig)




def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check()
    run_benchmarks(seed)


if __name__ == "__main__":
    main()
