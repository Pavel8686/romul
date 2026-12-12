"""
gui.py
B7 — GUI Romul на Gradio 6.x. Контейнер interface. Версия Romul v1.7.

Визуальный чат: Router → RAG / команда / unknown.
Формат сообщений: messages (role/content).
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gradio as gr

from core import Core
from memory import Memory
from links_manager import LinksManager
from salience import Salience
from consolidator import Consolidator
from retrospection import Retrospection
from unknown_memory import UnknownMemory
from feedback import FeedbackLoop
from rag import RAG
from router import Router
from generate_bpe import generate as generate_bpe
from llm_generate import generate as generate_llm


class RomulGUI:
    """GUI-обёртка над Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

        self.core = Core(self.root)
        self.core.load()
        self.memory = Memory(self.root)
        self.links = LinksManager(self.root)
        self.links.load()
        self.salience = Salience(halflife_seconds=300)
        self.consolidator = Consolidator(self.root)
        self.retrospection = Retrospection(self.root)
        self.unknown = UnknownMemory(self.root)
        self.feedback = FeedbackLoop(self.root)
        self.rag = RAG(self.root, use_llm=False)
        self.router = Router(self.root)

    def respond(self, message, history):
        """Обрабатывает сообщение пользователя. Возвращает (history, "")."""
        if not message.strip():
            return history, ""

        msg = message.strip()
        history = history or []

        # Добавляем сообщение пользователя в формате messages
        history.append({"role": "user", "content": msg})

        # Обрабатываем
        if msg.startswith("/"):
            response = self._handle_command(msg)
        else:
            route = self.router.classify(msg)
            if route["category"] == "unknown" and route["confidence"] < 0.4:
                self.unknown.add(msg, source="gui")
                response = (
                    f"🤔 Не понял запрос.\n"
                    f"Категория: {route['category']} "
                    f"(уверенность {route['confidence']})\n"
                    f"Запомнил в unknown — вернусь, когда стану умнее."
                )
            else:
                collections = route["collections"] or None
                result = self.rag.answer(msg, collections=collections)
                response = (
                    f"**{result['answer']}**\n\n"
                    f"*Уверенность: {result['confidence']} | "
                    f"Router: {route['category']} ({route['confidence']})*"
                )
                if result["citations"]:
                    response += "\n\n**Источники:**\n"
                    for i, c in enumerate(result["citations"][:3], 1):
                        response += f"{i}. `{c['source']}` (dist={c['distance']}) — {c['text'][:80]}...\n"

        # Добавляем ответ в формате messages
        history.append({"role": "assistant", "content": response})

        self.memory.add(msg, mem_type="working", source="gui")
        return history, ""

    def _handle_command(self, msg):
        parts = msg.split(maxsplit=2)
        cmd = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []

        if cmd in ("/quit", "/exit"):
            return "Romul GUI закроется при нажатии кнопки в браузере."
        elif cmd == "/help":
            return (
                "**Команды:**\n"
                "- `/help` — этот список\n"
                "- `/version` — версия\n"
                "- `/stats` — статистика\n"
                "- `/containers` — контейнеры\n"
                "- `/memory` — память\n"
                "- `/unknown` — unknown-записи\n"
                "- `/consolidate` — консолидация\n"
                "- `/ask <вопрос>` — RAG-ответ\n"
                "- `/generate-bpe <старт>` — сгенерировать текст (BPE)\n"
                "- `/route-test <текст>` — Router\n"
                "- `/feedback good|bad|fix <т>` — оценка"
                "- `/generate-llm <старт>` — сгенерировать текст (rugpt3small)"
            )
        elif cmd == "/version":
            s = self.core.stats()
            return f"Romul v{s['version']} ({s['stage']})"
        elif cmd == "/stats":
            s = self.core.stats()
            return (
                f"**Статистика Romul:**\n"
                f"- Версия: {s['version']}\n"
                f"- Стадия: {s['stage']}\n"
                f"- Контейнеров: {s['containers']}\n"
                f"- Блоков: {s['blocks']}\n"
                f"- Связей: {s['links']}\n"
                f"- Capabilities: {s['capabilities']}"
            )
        elif cmd == "/containers":
            lines = ["**Контейнеры:**"]
            for c in self.core.list_containers():
                n = len(self.core.list_blocks(c))
                lines.append(f"- `{c}`: {n} блоков")
            return "\n".join(lines)
        elif cmd == "/memory":
            stats = self.memory.stats()
            lines = ["**Память:**"]
            for t in ("working", "episodic", "semantic", "procedural"):
                c = stats.get(t, {}).get("count", 0)
                avg = stats.get(t, {}).get("avg_importance", 0.0)
                lines.append(f"- {t}: {c} записей (avg={avg})")
            lines.append(f"- archive: {stats.get('archive', {}).get('count', 0)}")
            lines.append(f"- ВСЕГО: {stats.get('total', 0)}")
            u = self.unknown.stats()
            lines.append(f"- unknown: {u['pending']} pending, {u['resolved']} resolved")
            return "\n".join(lines)
        elif cmd == "/unknown":
            records = self.unknown.list_all()
            if not records:
                return "Unknown пуст."
            lines = ["**Unknown-записи:**"]
            for r in records[:10]:
                lines.append(f"- `{r['id']}`: '{r['content'][:40]}' (retries={r['retries']})")
            return "\n".join(lines)
        elif cmd == "/consolidate":
            self.consolidator.full_cycle()
            return "✅ Консолидация завершена. См. отчёт в `containers/consolidation/logs/`."
        elif cmd == "/generate-bpe":
            if not args:
                return "Использование: `/generate-bpe <старт>`"
            prompt = " ".join(args)
            text = generate_bpe(prompt, length=50, temperature=0.8)
            return f"**Старт:** `{prompt}`\n\n{text}"
        elif cmd == "/generate-llm":
            if not args:
                print("Использование: /generate-llm <старт>")
                return
            prompt = " ".join(args)
            print(f"  [LLM rugpt3small, генерация...]")
            text = generate_llm(prompt, max_length=200, temperature=0.8)
            print(f"  {text}")
        elif cmd == "/ask":
            if not args:
                return "Использование: `/ask <вопрос>`"
            query = " ".join(args)
            result = self.rag.answer(query)
            text = f"**{result['answer']}**\n\n*Уверенность: {result['confidence']}*"
            if result["citations"]:
                text += "\n\n**Источники:**\n"
                for i, c in enumerate(result["citations"][:3], 1):
                    text += f"{i}. `{c['source']}` — {c['text'][:80]}...\n"
            return text
        elif cmd == "/route-test":
            if not args:
                return "Использование: `/route-test <текст>`"
            text = " ".join(args)
            route = self.router.classify(text)
            return (
                f"**Router:**\n"
                f"- Категория: `{route['category']}`\n"
                f"- Уверенность: {route['confidence']}\n"
                f"- Метод: {route['method']}\n"
                f"- Коллекции: {route['collections']}"
            )
        elif cmd == "/feedback":
            if not args:
                return "Использование: `/feedback good | bad | fix <текст>`"
            sub = args[0].lower()
            if sub == "good":
                self.feedback.good()
                return "✅ Зафиксировано: good."
            elif sub == "bad":
                self.feedback.bad()
                return "❌ Зафиксировано: bad."
            elif sub == "fix":
                if len(args) < 2:
                    return "Использование: `/feedback fix <текст>`"
                self.feedback.fix(" ".join(args[1:]))
                return "🔧 Зафиксировано: fix."
            return f"Неизвестный тип: {sub}"
        return f"Неизвестная команда: `{cmd}`. Введи `/help`."

    def get_stats_text(self):
        s = self.core.stats()
        return (
            f"**Romul v{s['version']}**\n"
            f"Контейнеров: {s['containers']} | "
            f"Блоков: {s['blocks']} | "
            f"Связей: {s['links']}"
        )

    def get_health_text(self):
        try:
            from health import HealthMonitor
            hm = HealthMonitor(self.root)
            m = hm.compute()
            return (
                f"**❤ Health Score: {m['health_score']} / 100**\n"
                f"- Средняя важность блоков: {m['avg_block_importance']}\n"
                f"- Средняя важность памяти: {m['avg_memory_importance']}\n"
                f"- Слабых связей: {m['weak_links']}"
            )
        except Exception as e:
            return f"Ошибка: {e}"


def build_ui():
    bot = RomulGUI()
    stats = bot.core.stats()

    with gr.Blocks(title="Romul") as demo:
        gr.Markdown(
            f"# 🧠 Romul\n"
            f"**Версия:** {stats['version']} | "
            f"**Контейнеров:** {stats['containers']} | "
            f"**Блоков:** {stats['blocks']}\n\n"
            f"Задай вопрос или введи команду (`/help`)."
        )

        chatbot = gr.Chatbot(
            label="Диалог",
            height=500,
        )

        with gr.Row():
            msg = gr.Textbox(
                label="Сообщение",
                placeholder="Задай вопрос или введи команду...",
                scale=4,
            )
            send_btn = gr.Button("📤 Отправить", variant="primary", scale=1)

        with gr.Row():
            clear_btn = gr.Button("🗑 Очистить")
            stats_btn = gr.Button("📊 Статистика")
            health_btn = gr.Button("❤ Health")
            unknown_btn = gr.Button("❓ Unknown")

        info_box = gr.Markdown("")

        def submit(message, history):
            return bot.respond(message, history)

        msg.submit(submit, [msg, chatbot], [chatbot, msg])
        send_btn.click(submit, [msg, chatbot], [chatbot, msg])
        clear_btn.click(lambda: ([], ""), None, [chatbot, msg])
        stats_btn.click(lambda: bot.get_stats_text(), None, info_box)
        health_btn.click(lambda: bot.get_health_text(), None, info_box)

        def show_unknown():
            records = bot.unknown.list_all()
            if not records:
                return "Unknown пуст."
            lines = ["**Unknown-записи:**"]
            for r in records[:20]:
                lines.append(f"- `{r['id']}`: '{r['content'][:50]}' "
                             f"(retries={r['retries']}, status={r['status']})")
            return "\n".join(lines)

        unknown_btn.click(show_unknown, None, info_box)

    return demo


if __name__ == "__main__":
    print("=" * 60)
    print("Запуск Romul GUI...")
    print("=" * 60)
    ui = build_ui()
    ui.launch(
        server_name="127.0.0.1",
        show_error=True,
        theme=gr.themes.Soft(),
    )