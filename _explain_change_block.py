    # =========================================================
    # V3.23.2: каузальный отчёт
    # =========================================================

    def explain_change(self, field, date_from, date_to):
        """V3.23.2: объяснить изменение поля через события.

        field: 'usd_rub', 'rate', 'inflation', 'gdp', 'oil'
        date_from, date_to: 'YYYY-MM-DD'
        """
        events = self.events.get_events(date_from, date_to)
        if not events:
            return f"Нет событий в диапазоне {date_from}..{date_to}."

        lines = [f"Изменение {field} за {date_from}..{date_to}:"]
        for e in events:
            sign = "🟢" if e["impact"] > 0 else ("🔴" if e["impact"] < 0 else "⚪")
            before = e.get("before_state") or {}
            after = e.get("after_state") or {}
            changes = []
            for k in after:
                if k in before and before[k] != after[k]:
                    changes.append(f"{k}: {before[k]} → {after[k]}")
            changes_str = f" ({', '.join(changes)})" if changes else ""
            lines.append(
                f"  {e['date']} [{e['event_type']}] {e['description']}"
                f"{changes_str} {sign}{e['impact']:+.2f}"
            )
        total = sum(e["impact"] for e in events)
        lines.append(f"\nСуммарный impact: {total:+.2f} ({len(events)} событий)")
        return "\n".join(lines)
