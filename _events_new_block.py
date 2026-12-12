        elif cmd == "/events":
            if not args:
                print("Использование:")
                print("  /events list [N]           — последние N событий")
                print("  /events explain <id>       — объяснить событие")
                print("  /events stats              — статистика")
                print("  /events summary <from> <to>— impact за период")
                print("  /events add <date> <type> \"<desc>\" <impact> — добавить (V3.23.2)")
                return
            sub = args[0].lower()

            # V3.23.2: /events add
            if sub == "add":
                if len(args) < 5:
                    print("Использование: /events add <YYYY-MM-DD> <type> \"<описание>\" <impact>")
                    print("Пример: /events add 2026-06-01 sanctions \"Новые санкции США\" -0.5")
                    print(f"Типы: {list(self.events.EVENT_TYPES.keys())}")
                    return
                date = args[1]
                event_type = args[2]
                rest = args[3:]
                try:
                    impact = float(rest[-1])
                    description = " ".join(rest[:-1]).strip('"').strip("'")
                except ValueError:
                    print("Ошибка: impact должен быть числом (-1.0 .. +1.0)")
                    return
                if event_type not in self.events.EVENT_TYPES:
                    print(f"Неизвестный event_type: {event_type}")
                    print(f"Допустимые: {list(self.events.EVENT_TYPES.keys())}")
                    return
                try:
                    event_id = self.events.add(
                        date=date,
                        event_type=event_type,
                        description=description,
                        impact=impact,
                        source="chat",
                    )
                    print(f"  ✅ Событие добавлено: #{event_id}")
                    print(f"     {date} [{event_type}] {description} (impact {impact:+.2f})")
                except Exception as e:
                    print(f"  ❌ Ошибка: {e}")

            elif sub == "list":
                n = int(args[1]) if len(args) > 1 else 10
                events = self.events.get_events(limit=n)
                if not events:
                    print("  Событий нет. Используй /events add.")
                    return
                for e in events:
                    sign = "🟢" if e["impact"] > 0 else ("🔴" if e["impact"] < 0 else "⚪")
                    print(f"  #{e['id']} {e['date']} [{e['event_type']:16s}] "
                          f"{e['description'][:50]:50s} {sign}{e['impact']:+.2f}")
            elif sub == "explain":
                if len(args) < 2:
                    print("Использование: /events explain <id>")
                    return
                print(f"  {self.events.explain(int(args[1]))}")
            elif sub == "stats":
                s = self.events.stats()
                print(f"  events: {s['count']} | "
                      f"min: {s['min_date']} | max: {s['max_date']} | "
                      f"avg_impact: {s['avg_impact']:+.2f}")
                if s["types"]:
                    types_str = ", ".join(f"{t}={n}" for t, n in s["types"].items())
                    print(f"  types: {types_str}")
                print(f"  db: {s['db_path']}")
            elif sub == "summary":
                if len(args) < 3:
                    print("Использование: /events summary <YYYY-MM-DD> <YYYY-MM-DD>")
                    return
                sm = self.events.impact_summary(args[1], args[2])
                sign = "🟢" if sm["sum"] > 0 else ("🔴" if sm["sum"] < 0 else "⚪")
                print(f"  {sm['date_from']} .. {sm['date_to']}: "
                      f"impact {sign}{sm['sum']:+.2f} ({sm['count']} событий)")
                for e in sm["events"]:
                    print(f"    {e['date']} [{e['event_type']:16s}] {e['impact']:+.2f} — "
                          f"{e['description'][:50]}")
            else:
                print(f"Неизвестная подкоманда: {sub}")

        # V3.23.2: /macro explain
        elif cmd == "/macro":
            if not args:
                print("Использование: /macro explain <field> <from> <to>")
                print("  field: usd_rub, rate, inflation, gdp, oil")
                return
            sub = args[0].lower()
            if sub == "explain" and len(args) >= 4:
                field, date_from, date_to = args[1], args[2], args[3]
                try:
                    from macro_model import MacroModel
                    mm = MacroModel(self.root)
                    print(mm.explain_change(field, date_from, date_to))
                except Exception as e:
                    print(f"  ❌ Ошибка: {e}")
            else:
                print("Использование: /macro explain <field> <YYYY-MM-DD> <YYYY-MM-DD>")
