from pathlib import Path
p = Path(r"G:\Romul\scripts\strong_test_generator.py")
src = p.read_bytes().decode("utf-8-sig")
if "CPU-1 FIX" in src:
    print("already patched, skip")
else:
    BLOCK = '''


# CPU-1 FIX: route is_anagram_palindrome before is_palindrome (was stolen)
def _cpu1_reorder_anagram_palindrome():
    if "is_anagram_palindrome" not in SPECS:
        return
    if "is_palindrome" not in SPECS:
        return
    _keys = list(SPECS.keys())
    if _keys.index("is_anagram_palindrome") < _keys.index("is_palindrome"):
        return
    _spec = SPECS.pop("is_anagram_palindrome")
    _ordered = {}
    for _k, _v in SPECS.items():
        if _k == "is_palindrome":
            _ordered["is_anagram_palindrome"] = _spec
        _ordered[_k] = _v
    SPECS.clear()
    SPECS.update(_ordered)


_cpu1_reorder_anagram_palindrome()
'''
    src = src + BLOCK
    compile(src, str(p), "exec")
    p.write_text(src, encoding="utf-8")
    print("patched OK, size:", p.stat().st_size)
