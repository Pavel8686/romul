# G:\Romul\scripts\_patch_core_fixes.py
"""Core v2: 3 фикса (Router fallback, drop = deactivate, state persistent)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4216f"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

changes = 0

# FIX1: think — Router fallback (если category=None — general, не Router)
OLD1 = '''                # Определить категорию (Router)
                if category is None:
                    try:
                        from scripts.router import Router
                        route = Router().route(question)
                        category = route.get("category", "general")
                    except Exception:
                        category = "general"'''
NEW1 = '''                # V4.21.6: category — из аргумента или general (Router — опционально)
                if category is None:
                    try:
                        from scripts.router import Router
                        route = Router().route(question)
                        cat_from_router = route.get("category", "general")
                        # Router может вернуть list/dict — fallback
                        if isinstance(cat_from_router, str):
                            category = cat_from_router
                        else:
                            category = "general"
                    except Exception:
                        category = "general"'''
if OLD1 in text:
    text = text.replace(OLD1, NEW1, 1)
    changes += 1
    print("  FIX1: think — Router fallback")

# FIX2: drop_adapter — деактивировать (не удалять)
OLD2 = '''    def drop_adapter(self, category: Optional[str] = None) -> bool:
        """Удалить временный LoRA (или деактивировать)."""
        cat = category or self._active_adapter
        if not cat:
            print("[Core] drop_adapter: нет активного адаптера")
            return False
        path = self.adapters_dir / cat
        if path.exists():
            try:
                shutil.rmtree(path)
                print(f"[Core] adapter removed: {path}")
            except Exception as e:
                print(f"[Core] remove error: {e}")
                return False
        self._active_adapter = None
        if self.episodic:
            try:
                self.episodic.add("adapter_dropped", category=cat,
                                  outcome="removed", context={"path": str(path)})
            except Exception:
                pass
        return True'''

NEW2 = '''    def drop_adapter(self, category: Optional[str] = None, delete: bool = False) -> bool:
        """Деактивировать временный LoRA (delete=False) или удалить (delete=True)."""
        cat = category or self._active_adapter
        if not cat:
            print("[Core] drop_adapter: нет активного адаптера")
            return False
        path = self.adapters_dir / cat
        if delete and path.exists():
            try:
                shutil.rmtree(path)
                print(f"[Core] adapter removed: {path}")
            except Exception as e:
                print(f"[Core] remove error: {e}")
                return False
        else:
            print(f"[Core] adapter deactivated: {cat} (файлы сохранены)")
        self._active_adapter = None
        self._save_state()
        if self.episodic:
            try:
                self.episodic.add("adapter_dropped", category=cat,
                                  outcome=("removed" if delete else "deactivated"),
                                  context={"path": str(path), "deleted": delete})
            except Exception:
                pass
        return True'''

if OLD2 in text:
    text = text.replace(OLD2, NEW2, 1)
    changes += 1
    print("  FIX2: drop_adapter — deactivate (delete=False)")

# FIX3: _active_adapter — persistent (state.json)
# 1) В __init__ — _load_state
OLD3 = '''        self._active_adapter: Optional[str] = None'''
NEW3 = '''        self._active_adapter: Optional[str] = None
        self._load_state()'''
if OLD3 in text:
    text = text.replace(OLD3, NEW3, 1)
    changes += 1
    print("  FIX3a: __init__ — _load_state")

# 2) Добавить _load_state / _save_state методы в класс (перед "def status")
OLD4 = '''    # =========================================================
    # Статус
    # =========================================================
    def status(self) -> dict:'''
NEW4 = '''    # =========================================================
    # State (persistent)
    # =========================================================
    def _state_path(self) -> Path:
        return Path(_ROOT) / "data" / "core_state.json"

    def _load_state(self):
        p = self._state_path()
        if p.exists():
            try:
                import json as _json
                data = _json.loads(p.read_text(encoding="utf-8"))
                self._active_adapter = data.get("active_adapter")
            except Exception as e:
                print(f"[Core] _load_state error: {e}")

    def _save_state(self):
        p = self._state_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            import json as _json
            p.write_text(_json.dumps({
                "active_adapter": self._active_adapter,
                "ts": time.time(),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            print(f"[Core] _save_state error: {e}")

    # =========================================================
    # Статус
    # =========================================================
    def status(self) -> dict:'''
if OLD4 in text:
    text = text.replace(OLD4, NEW4, 1)
    changes += 1
    print("  FIX3b: _load_state / _save_state")

# 3) use_adapter — _save_state
OLD5 = '''        self._active_adapter = category
        print(f"[Core] use_adapter: {category} (временный)")'''
NEW5 = '''        self._active_adapter = category
        self._save_state()
        print(f"[Core] use_adapter: {category} (временный)")'''
if OLD5 in text:
    text = text.replace(OLD5, NEW5, 1)
    changes += 1
    print("  FIX3c: use_adapter — _save_state")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: {changes} замен применено")