import argparse
import bisect
import random
import statistics
import time
import matplotlib.pyplot as plt


def linear_search(a: list[int], key: int) -> tuple[int, int]:
    comparisons = 0
    for i, val in enumerate(a):
        comparisons += 1
        if val == key:
            return i, comparisons
    return -1, comparisons

def binary_search(a: list[int], key: int) -> tuple[int, int]:
    lo, hi, cmp_cnt = 0, len(a) - 1, 0
    while lo <= hi:
        mid = (lo + hi) // 2
        cmp_cnt += 1
        if a[mid] == key:
            return mid, cmp_cnt
        lo, hi = (mid + 1, hi) if a[mid] < key else (lo, mid - 1)
    return -1, cmp_cnt

def interpolation_search(a: list[int], key: int) -> tuple[int, int]:
    lo, hi, cmp_cnt = 0, len(a) - 1, 0
    while lo <= hi:
        cmp_cnt += 1
        if key < a[lo] or key > a[hi]:
            return -1, cmp_cnt
        diff = a[hi] - a[lo]
        if diff == 0:
            return (lo, cmp_cnt) if a[lo] == key else (-1, cmp_cnt)
        pos = lo + (key - a[lo]) * (hi - lo) // diff
        cmp_cnt += 1
        if a[pos] == key:
            return pos, cmp_cnt
        lo, hi = (pos + 1, hi) if a[pos] < key else (lo, pos - 1)
    return -1, cmp_cnt

def make_dataset(n: int, distribution: str, rng: random.Random) -> list[int]:
    """Отсортированный массив n ключей: 'uniform' — равномерное распределение,
    'exponential' — неравномерное (экспоненциальное, значения сгущаются у нуля)."""
    if distribution == "uniform":
        return sorted(rng.randint(0, 10 * n) for _ in range(n))
    if distribution == "exponential":
        return sorted(int(rng.expovariate(1.0 / 1000.0)) for _ in range(n))
    raise ValueError(f"неизвестное распределение: {distribution!r}")


def pick_keys(a: list[int], rng: random.Random, count: int,
              present: bool) -> list[int]:
    """count ключей для серии поисков: присутствующие берутся из массива,
    отсутствующие подбираются вне множества его значений."""
    if present:
        return [a[rng.randrange(len(a))] for _ in range(count)]
    have = set(a)
    hi = (a[-1] if a else 0) + 2
    keys: list[int] = []
    while len(keys) < count:
        k = rng.randint(-hi, hi)
        if k not in have:
            keys.append(k)
    return keys


# ---------------------------------------------------------------------------
# 3. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------

ALGORITHMS = [
    ("linear", linear_search),
    ("binary", binary_search),
    ("interpolation", interpolation_search),
]


def self_check() -> None:
    """Граничные случаи + сверка с эталоном (оператор in, list.index, bisect)."""
    for name, fn in ALGORITHMS:
        # Пустой массив: элемент не найден, сравнений нет.
        assert fn([], 1) == (-1, 0), f"{name}: пустой массив"
        # Один элемент: найден / не найден.
        assert fn([7], 7)[0] == 0, f"{name}: один элемент, ключ найден"
        assert fn([7], 3)[0] == -1, f"{name}: один элемент, ключ отсутствует"
        # Первый, последний и отсутствующие ключи (внутри и вне диапазона).
        a = [1, 3, 3, 5, 8, 13, 21]
        assert fn(a, 1)[0] == 0, f"{name}: первый элемент"
        assert fn(a, 21)[0] == len(a) - 1, f"{name}: последний элемент"
        assert fn(a, 4)[0] == -1, f"{name}: отсутствующий ключ внутри диапазона"
        assert fn(a, 100)[0] == -1, f"{name}: ключ вне диапазона"

    # Сверка с эталоном стандартной библиотеки на случайных массивах.
    rng = random.Random(0)
    for _ in range(300):
        a = sorted(rng.randint(0, 60) for _ in range(rng.randint(1, 40)))
        key = rng.randint(-5, 65)
        # Эталон присутствия ключа — bisect_left (и, эквивалентно, оператор in).
        j = bisect.bisect_left(a, key)
        present = j < len(a) and a[j] == key
        assert present == (key in a)
        for name, fn in ALGORITHMS:
            idx, cmp_count = fn(a, key)
            assert cmp_count >= 1, f"{name}: счётчик сравнений не ведётся"
            if present:
                # При дубликатах бинарный/интерполяционный могут вернуть
                # любое вхождение — проверяем значение по индексу.
                assert idx != -1 and a[idx] == key, f"{name}: ключ не найден"
            else:
                assert idx == -1, f"{name}: найден отсутствующий ключ"
        # Линейный поиск обязан возвращать первое вхождение — эталон list.index.
        if present:
            assert linear_search(a, key)[0] == a.index(key)
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 4. Бенчмарк: сравнения и время от n (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5      # число повторов серии замеров (берётся медиана)
N_KEYS = 200     # число ключей в одной серии поисков


def bench(fn, a: list[int], keys: list[int]) -> float:
    """Медиана времени одной серии поисков по REPEATS запускам, с прогревом."""
    for k in keys:  # прогрев — не учитывается
        fn(a, k)
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        for k in keys:
            fn(a, k)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def mean_comparisons(fn, a: list[int], keys: list[int]) -> float:
    """Среднее число сравнений ключей на один поиск."""
    return statistics.mean(fn(a, k)[1] for k in keys)


def run_benchmarks(seed: int) -> None:
    rng = random.Random(seed)
    for dist in ("uniform", "exponential"):
        print(f"\nРаспределение: {dist}")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        data = {f"{name}_{p}": [] for name, _ in ALGORITHMS for p in (True, False)}
        for n in SIZES:
            a = make_dataset(n, dist, rng)
            for p in (True, False):
                keys = pick_keys(a, rng, N_KEYS, p)
                for name, fn in ALGORITHMS:
                    if name == "linear" and n > 30_000:
                        continue
                    c, t = mean_comparisons(fn, a, keys), bench(fn, a, keys)
                    data[f"{name}_{p}"].append((n, c, t))
                    print(f"n={n:>7} {'есть' if p else 'нет ':<4} {name:<13} cmp={c:>8.1f} t={t:.6f}s")
        for k, pts in data.items():
            if pts:
                xs, cs, ts = zip(*pts)
                ax1.loglog(xs, cs, marker="o", label=k)
                ax2.loglog(xs, ts, marker="o", label=k)
        for ax, title in ((ax1, "Сравнения от n"), (ax2, "Время от n (с)")):
            ax.set_title(f"{dist}: {title}")
            ax.grid(True, which="both", ls="--", alpha=0.5)
            ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(f"bench_{dist}.png", dpi=150)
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
