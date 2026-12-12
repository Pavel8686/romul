import ast, shutil, sys
from pathlib import Path

CHAT = Path(r"D:\Romul\scripts\chat.py")
BAK  = Path(r"D:\Romul\scripts\chat.py.bak_v3.30_A1c")

OLD = (
    '    if "Task:" not in content:\n'
    '        return True\n'
)

NEW = (
    '    if "Task:" not in content:\n'
    '        # v3.30-A1c: не мусор, если это задача кодинга (даже без \'Task:\')\n'
    '        low = content.lower()\n'
    '        coding_markers = (\n'
    '            "password_issues", "paginate_feed",\n'
    '            "реализуй", "напиши функци", "напиши генератор",\n'
    '            "def ", "функци", "генератор",\n'
    '        )\n'
    '        if any(m in low for m in coding_markers):\n'
    '            return False\n'
    '        return True\n'
)


def read_source(path):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    had_crlf = "\r\n" in text
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, has_bom, had_crlf


def write_source(path, text, has_bom, had_crlf):
    if had_crlf:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    if has_bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def guard(cond, msg):
    if not cond:
        print("  X GUARD: " + msg)
        sys.exit(1)
    print("  OK " + msg)


def main():
    print("=" * 60)
    print("apply_v3.30_A1c.py - _is_garbage_unknown: не мусор для кодинга")
    print("=" * 60)

    guard(CHAT.exists(), str(CHAT) + " exists")
    shutil.copy2(CHAT, BAK)
    print("  backup: " + BAK.name)

    text, has_bom, had_crlf = read_source(CHAT)
    original = text
    print("  read: %d chars, BOM=%s, CRLF=%s" % (len(text), has_bom, had_crlf))

    guard("def _is_garbage_unknown(rec):" in text, "func _is_garbage_unknown exists")
    guard(OLD in text, "old check 'Task: not in content' found")
    guard(NEW not in text, "new check not yet inserted (no dup)")

    text = text.replace(OLD, NEW, 1)
    guard('v3.30-A1c: не мусор, если это задача кодинга' in text, "A1c inserted")

    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print("  X SyntaxError: %s" % e)
        shutil.copy2(BAK, CHAT)
        print("  rollback from .bak")
        sys.exit(1)

    write_source(CHAT, text, has_bom, had_crlf)
    print("  written %s: %d -> %d chars (CRLF=%s)" % (CHAT.name, len(original), len(text), had_crlf))
    print("=" * 60)
    print("DONE: A1c applied.")
    print("=" * 60)


if __name__ == "__main__":
    main()