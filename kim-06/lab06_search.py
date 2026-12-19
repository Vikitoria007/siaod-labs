def linear_search(items: list[int], target: int) -> tuple[int, int]:
    checks = 0
    for idx, val in enumerate(items):
        checks += 1
        if val == target:
            return idx, checks
    return -1, checks
