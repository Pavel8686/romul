from pathlib import Path
CHAT = Path("scripts/chat.py")
src = CHAT.read_text(encoding="utf-8")

OLD = '''            sub = args[0].lower()
            if sub == "explain" and len(args) >= 4:
                field, date_from, date_to = args[1], args[2], args[3]
                try:
                    from macro_model import MacroModel
                    mm = MacroModel(self.root)
                    print(mm.explain_change(field, date_from, date_to))
                except Exception as e:
                    print(f"  \u274c \u041e\u0448\u0438\u0431\u043a\u0430: {e}")
            else:
                print("\u0418\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435: /macro explain <field> <YYYY-MM-DD> <YYYY-MM-DD>")
'''

NEW = '''            sub = args[0].lower()

            if sub == "explain" and len(args) >= 4:
                field, date_from, date_to = args[1], args[2], args[3]
                try:
                    from macro_model import MacroModel
                    mm = MacroModel(self.root)
                    print(mm.explain_change(field, date_from, date_to))
                except Exception as e:
                    print(f"  \u274c \u041e\u0448\u0438\u0431\u043a\u0430: {e}")

            elif sub in ("forecast", "var", "scenario", "status"):
                try:
                    from macro_forecast import MacroForecaster
                    mf = MacroForecaster(self.root)
                except Exception as e:
                    print(f"  \u274c macro_forecast \u043d\u0435\u0434\u043e\u0441\u0442\u0443\u043f\u0435\u043d: {e}")
                    return
                if sub == "status":
                    print(mf.status_report())
                elif sub == "var":
                    print(mf.var_report())
                elif sub == "forecast":
                    var = args[1] if len(args) > 1 else "rate"
                    hor = int(args[2]) if len(args) > 2 and args[2].isdigit() else 6
                    print(mf.forecast_report(var, hor))
                elif sub == "scenario":
                    if len(args) < 3:
                        print("\u0418\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435: /macro scenario <var> <shock> [horizon]")
                        print("  \u043f\u0440\u0438\u043c\u0435\u0440: /macro scenario rate +2 6")
                        return
                    try:
                        var = args[1]
                        shock = float(args[2])
                        hor = int(args[3]) if len(args) > 3 and args[3].isdigit() else 6
                        print(mf.scenario_report(var, shock, hor))
                    except ValueError as e:
                        print(f"  \u274c \u041d\u0435\u0432\u0435\u0440\u043d\u044b\u0439 \u0430\u0440\u0433\u0443\u043c\u0435\u043d\u0442: {e}")
            else:
                print("\u0418\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u0435:")
                print("  /macro explain <field> <YYYY-MM-DD> <YYYY-MM-DD>")
                print("  /macro forecast [var] [horizon]")
                print("  /macro var")
                print("  /macro scenario <var> <shock> [horizon]")
                print("  /macro status")
'''

if OLD not in src:
    print("NOT FOUND")
    raise SystemExit(1)
CHAT.write_text(src.replace(OLD, NEW, 1), encoding="utf-8")
print("PATCH APPLIED")
