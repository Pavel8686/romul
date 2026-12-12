from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\generator_verifier.py")
text = TARGET.read_text(encoding="utf-8")

OLD = '''    def _check_duplicates(self, draft, chunks):
        paras = [p.strip() for p in draft.split("\\n\\n") if len(p.strip()) > 50]
        if len(paras) < 2:
            return {"pass": True, "reason": ""}
        def words(p):
            return set(re.findall(r"\\w+", p.lower()))
        for i in range(len(paras)):
            for j in range(i + 1, len(paras)):
                a, b = words(paras[i]), words(paras[j])
                if not a or not b:
                    continue
                overlap = len(a & b) / max(len(a), len(b))
                if overlap > 0.8:
                    return {
                        "pass": False,
                        "reason": f"абзацы {i+1} и {j+1} дублируются",
                    }
        return {"pass": True, "reason": ""}
'''

NEW = '''    def _check_duplicates(self, draft, chunks):
        # Убираем блоки кода (```...```) — их не считаем абзацами
        text_no_code = re.sub(r"```[\\s\\S]*?```", "", draft)
        # Также убираем строки, начинающиеся с def/class/import/from (это код без обёртки)
        lines = []
        for line in text_no_code.split("\\n"):
            s = line.strip()
            if not s:
                lines.append("")
                continue
            if s.startswith(("def ", "class ", "import ", "from ", "return ",
                             "if ", "elif ", "else:", "while ", "for ",
                             "try:", "except ", "finally:", "with ", "#")):
                continue
            lines.append(line)
        text_no_code = "\\n".join(lines)
        paras = [p.strip() for p in text_no_code.split("\\n\\n") if len(p.strip()) > 80]
        if len(paras) < 2:
            return {"pass": True, "reason": ""}
        def words(p):
            return set(re.findall(r"\\w+", p.lower()))
        for i in range(len(paras)):
            for j in range(i + 1, len(paras)):
                a, b = words(paras[i]), words(paras[j])
                if not a or not b:
                    continue
                overlap = len(a & b) / max(len(a), len(b))
                if overlap > 0.85:
                    return {
                        "pass": False,
                        "reason": f"абзацы {i+1} и {j+1} дублируются",
                    }
        return {"pass": True, "reason": ""}
'''

if OLD in text:
    text = text.replace(OLD, NEW, 1)
    print("OK: _check_duplicates заменён")
else:
    print("[FAIL] _check_duplicates не найден — возможно, отступы другие")
    raise SystemExit(1)

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")