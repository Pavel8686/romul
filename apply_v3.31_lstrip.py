from pathlib import Path
P = Path("scripts/chat.py")
src = P.read_text(encoding="utf-8")

OLD = '''                    user_input = input("> ").strip()
'''
NEW = '''                    user_input = input("> ").strip().lstrip(">").strip()
'''
if OLD not in src:
    print("NOT FOUND: input line")
    raise SystemExit(1)
src = src.replace(OLD, NEW, 1)

OLD2 = '''                if user_input.startswith("/"):
                    self.handle_command(user_input)
                else:
                    self.handle_free_text(user_input)
'''
NEW2 = '''                # v3.31.6: нормализуем "\\quit" -> "/quit", "> /ask" -> "/ask"
                _norm = user_input.replace("\\\\", "/").lstrip(">").strip()
                if _norm.startswith("/"):
                    self.handle_command(_norm)
                else:
                    self.handle_free_text(user_input)
'''
if OLD2 not in src:
    print("NOT FOUND: startswith block")
    raise SystemExit(1)
src = src.replace(OLD2, NEW2, 1)

P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
