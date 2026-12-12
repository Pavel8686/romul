# G:\Romul\scripts\core_v2.py
"""Core v2 — Ядро Romul (Qwen 32B + RAG + replay + адаптеры).

Идеальная модель из «Нового видения»:
- Ядро (Core) — Qwen 32B (Ollama), рабочая память, всегда активно.
- Адаптер (Adapter) — временный LoRA (adapters/<cat>/), быстрая адаптация.
- Консолидация — EWC + LoRA → в ядро (не в адаптер), защита старых весов.
- Критик, MetaCritic, WorldModelML, Episodic — уже есть.

Usage:
    core = Core()
    answer = core.think("Что такое RSI?")  # Qwen + RAG + replay
    core.use_adapter("finance")  # временный LoRA
    core.consolidate("finance")  # LoRA + EWC → в ядро
    core.drop_adapter("finance")  # удалить временный
    core.status()  # {ollama, adapters, replay, episodic}
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5-coder:32b"


class Core:
    """Ядро Romul (Qwen 32B + RAG + replay + адаптеры)."""

    def __init__(self, adapters_dir: str = "adapters",
                 models_dir: str = "models/v4.21"):
        self.adapters_dir = Path(_ROOT) / adapters_dir
        self.models_dir = Path(_ROOT) / models_dir
        self.adapters_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self._active_adapter: Optional[str] = None
        self._load_state()
        # Lazy-инициализация зависимостей
        self._vs = None
        self._rag = None
        self._replay = None
        self._episodic = None

    # =========================================================
    # Lazy-зависимости
    # =========================================================
    @property
    def vs(self):
        if self._vs is None:
            try:
                from scripts.vector_store import VectorStore
                self._vs = VectorStore()
            except Exception as e:
                print(f"[Core] VectorStore error: {e}")
                self._vs = False
        return self._vs if self._vs is not False else None

    @property
    def rag(self):
        if self._rag is None:
            try:
                from scripts.rag import RAG
                self._rag = RAG()
            except Exception as e:
                print(f"[Core] RAG error: {e}")
                self._rag = False
        return self._rag if self._rag is not False else None

    @property
    def replay(self):
        if self._replay is None:
            try:
                from scripts.replay_buffer import ReplayBuffer
                self._replay = ReplayBuffer()
            except Exception as e:
                print(f"[Core] ReplayBuffer error: {e}")
                self._replay = False
        return self._replay if self._replay is not False else None

    @property
    def episodic(self):
        if self._episodic is None:
            try:
                from scripts.episodic_memory import EpisodicMemory
                self._episodic = EpisodicMemory()
            except Exception as e:
                print(f"[Core] EpisodicMemory error: {e}")
                self._episodic = False
        return self._episodic if self._episodic is not False else None

    # =========================================================
    # LLM (Ollama)
    # =========================================================
    def _llm(self, prompt: str, temperature: float = 0.3,
             max_tokens: int = 512, stop: Optional[list[str]] = None,
             model: Optional[str] = None) -> str:
        try:
            import requests
            model_name = model or OLLAMA_MODEL
            # V4.22.1: romul-finance — llama-cpp-python (Ollama не знает gpt2 pre-tokenizer)
            if model_name == "romul-finance":
                try:
                    from llama_cpp import Llama
                    gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance_llama-bpe.gguf")
                    if not Path(gguf_path).exists():
                        gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance.gguf")
                    llm = Llama(model_path=gguf_path, n_ctx=2048, verbose=False)
                    out = llm(prompt, max_tokens=max_tokens, temperature=temperature,
                              top_p=0.9, repeat_penalty=1.5, frequency_penalty=0.5)
                    return out["choices"][0]["text"].strip()
                except Exception as e:
                    print(f"[Core] llama-cpp error: {e}")
                    model_name = OLLAMA_MODEL
            # V4.22.2: core_coding — llama-cpp-python
            if model_name == "core_coding":
                try:
                    from llama_cpp import Llama
                    gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_coding_llama-bpe.gguf")
                    llm = Llama(model_path=gguf_path, n_ctx=2048, verbose=False)
                    out = llm(prompt, max_tokens=max_tokens, temperature=temperature,
                              top_p=0.9, repeat_penalty=1.5, frequency_penalty=0.5)
                    return out["choices"][0]["text"].strip()
                except Exception as e:
                    print(f"[Core] llama-cpp coding error: {e}")
                    model_name = OLLAMA_MODEL
            r = requests.post(
                OLLAMA_URL,
                json={
                    "model": model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": max_tokens},
                    **({"stop": stop} if stop else {}),
                },
                timeout=300,
            )
            r.raise_for_status()
            return r.json().get("response", "").strip()
        except Exception as e:
            print(f"[Core] LLM error: {e}")
            return ""

    # =========================================================
    # think — основная функция ядра
    # =========================================================
    def think(self, question: str, category: Optional[str] = None,
              use_rag: bool = True, use_replay: bool = True,
              max_tokens: int = 512) -> dict:
        """Ядро думает: Qwen + RAG + replay (few-shot)."""
        chunks = []
        if use_rag and self.rag:
            try:
                # V4.21.6: category — из аргумента или general (Router — опционально)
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
                        category = "general"
                result = self.rag.answer(question)
                chunks = result.get("citations", []) or result.get("chunks", [])
            except Exception as e:
                print(f"[Core] RAG error: {e}")

        few_shot = ""
        if use_replay and self.replay and category:
            try:
                samples = self.replay.sample(n=3, category=category)
                if samples:
                    few_shot = "\n".join(
                        f"Q: {s.get('prompt', '')[:100]}\nA: {s.get('answer', '')[:200]}"
                        for s in samples if isinstance(s, dict)
                    )
            except Exception as e:
                print(f"[Core] replay error: {e}")

        context = "\n\n".join(
            (c.get("full_text") or c.get("text") or "")[:500]
            for c in chunks[:3]
        )

        prompt = f"Ты — Romul, самообучающаяся система. Отвечай по-русски.\n"
        if category:
            prompt += f"Категория: {category}\n"
        if context:
            prompt += f"\nКонтекст:\n{context}\n"
        if few_shot:
            prompt += f"\nПримеры (few-shot):\n{few_shot}\n"
        prompt += f"\nВопрос: {question}\nОтвет:"

        # V4.22.2b: coding → Qwen 32B (rugpt3small quality плохое)
        # core_coding отключён до v4.22.3 (EWC на Qwen 32B)
        chosen_model = OLLAMA_MODEL
        if category == "finance" and self._has_ollama_model("romul-finance"):
            chosen_model = "romul-finance"
        answer = self._llm(prompt, temperature=0.3, max_tokens=max_tokens, model=chosen_model)

        # Episodic
        if self.episodic:
            try:
                self.episodic.add(
                    "think", category=category or "general",
                    context={"question": question[:120], "chunks": len(chunks),
                             "replay": bool(few_shot)},
                    outcome=f"answer_len={len(answer)}",
                )
            except Exception:
                pass

        return {
            "question": question,
            "category": category,
            "answer": answer,
            "chunks": len(chunks),
            "replay": bool(few_shot),
            "adapter": self._active_adapter,
            "method": "qwen_32b",
        }

    def _has_ollama_model(self, name: str) -> bool:
        """V4.22.5: romul-finance / core_coding — файл GGUF (llama-cpp)."""
        if name == "romul-finance":
            gguf = Path(_ROOT) / "models" / "v4.21" / "core_finance_llama-bpe.gguf"
            if gguf.exists():
                return True
        if name == "core_coding":
            gguf = Path(_ROOT) / "models" / "v4.21" / "core_coding_llama-bpe.gguf"
            if gguf.exists():
                return True
        try:
            import requests
            r = requests.get("http://localhost:11434/api/tags", timeout=5)
            r.raise_for_status()
            models = [m.get("name", "") for m in r.json().get("models", [])]
            return any(name in m for m in models)
        except Exception:
            return False


    def use_adapter(self, category: str) -> bool:
        """Включить временный LoRA для категории."""
        path = self.adapters_dir / category
        if not path.exists() or not (path / "adapter_config.json").exists():
            print(f"[Core] adapter not found: {path}")
            return False
        self._active_adapter = category
        self._save_state()
        print(f"[Core] use_adapter: {category} (временный)")
        if self.episodic:
            try:
                self.episodic.add("adapter_used", category=category,
                                  outcome="active", context={"path": str(path)})
            except Exception:
                pass
        return True

    def drop_adapter(self, category: Optional[str] = None, delete: bool = False) -> bool:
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
        return True

    # =========================================================
    # Консолидация (LoRA + EWC → в ядро)
    # =========================================================
    def consolidate(self, category: str, lam: float = 1000.0) -> dict:
        """Консолидация: LoRA + EWC → в ядро (не в адаптер).

        Шаги:
        1. Загрузить LoRA-адаптер (adapters/<cat>/).
        2. Загрузить EWC (adapters/<cat>/ewc.pt).
        3. Fine-tune **в ядро** (merge LoRA weights в base + EWC loss).
        4. Удалить временный адаптер (adapters/<cat>/).
        5. Сохранить consolidated-модель (models/v4.21/core_<cat>.pt).
        """
        adapter_path = self.adapters_dir / category
        if not adapter_path.exists():
            return {"success": False, "error": f"adapter not found: {adapter_path}"}

        ewc_path = adapter_path / "ewc.pt"
        if not ewc_path.exists():
            return {"success": False, "error": f"EWC not found: {ewc_path}"}

        # Данные для консолидации — из replay (category)
        data = []
        if self.replay:
            try:
                data = self.replay.sample(n=100, category=category)
            except Exception:
                pass
        if not data:
            print(f"[Core] consolidate: нет данных в replay для {category}")
            return {"success": False, "error": "no replay data"}

        # LoRA + EWC → в ядро
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from peft import PeftModel
            from scripts.ewc import EWC
            import torch
            from torch.utils.data import DataLoader, Dataset

            base_name = "ai-forever/rugpt3small_based_on_gpt2"
            print(f"[Core] consolidate {category}: load base + LoRA")
            tokenizer = AutoTokenizer.from_pretrained(base_name)
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token
            base = AutoModelForCausalLM.from_pretrained(base_name)
            model = PeftModel.from_pretrained(base, str(adapter_path))

            # Merge LoRA в base (в ядро!)
            print("[Core] merge LoRA → core (in place)")
            model = model.merge_and_unload()
            # V4.21.6min: разморозить веса (иначе loss.backward() — no grad)
            for p in model.parameters():
                p.requires_grad = True

            # EWC (защита от забывания)
            ewc = EWC.load(str(ewc_path), model)
            print(f"[Core] EWC loaded: {ewc.stats()}")

            # Данные
            texts = [s.get("answer", "") for s in data if isinstance(s, dict)][:50]

            class TD(Dataset):
                def __init__(self, texts):
                    self.enc = tokenizer(texts, truncation=True, padding="max_length",
                                         max_length=128, return_tensors="pt")
                def __len__(self):
                    return self.enc["input_ids"].shape[0]
                def __getitem__(self, i):
                    return {"input_ids": self.enc["input_ids"][i],
                            "attention_mask": self.enc["attention_mask"][i],
                            "labels": self.enc["input_ids"][i]}

            loader = DataLoader(TD(texts), batch_size=4, shuffle=True)
            opt = torch.optim.AdamW(model.parameters(), lr=1e-5)
            model.train()
            total_loss = 0.0
            for epoch in range(1):
                for batch in loader:
                    opt.zero_grad()
                    out = model(**batch)
                    loss = out.loss + ewc.loss(model, lam=lam)
                    loss.backward()
                    opt.step()
                    total_loss += loss.item()
            avg_loss = total_loss / max(len(loader), 1)
            print(f"[Core] consolidate loss: {avg_loss:.4f}")

            # Сохранить consolidated-модель
            out_dir = self.models_dir / f"core_{category}"
            out_dir.mkdir(parents=True, exist_ok=True)
            model.save_pretrained(str(out_dir))
            tokenizer.save_pretrained(str(out_dir))
            print(f"[Core] core saved: {out_dir}")

            # Удалить временный адаптер
            shutil.rmtree(adapter_path)
            print(f"[Core] adapter removed (consolidated): {adapter_path}")

            if self.episodic:
                try:
                    self.episodic.add("consolidated", category=category,
                                      context={"loss": round(avg_loss, 4),
                                               "samples": len(texts),
                                               "core_path": str(out_dir)},
                                      outcome=f"loss={avg_loss:.4f}")
                except Exception:
                    pass

            return {
                "success": True,
                "category": category,
                "loss": round(avg_loss, 4),
                "samples": len(texts),
                "core_path": str(out_dir),
            }
        except Exception as e:
            import traceback
            print(f"[Core] consolidate error: {e}")
            traceback.print_exc()
            return {"success": False, "error": str(e)}

    # =========================================================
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
    def status(self) -> dict:
        adapters = []
        if self.adapters_dir.exists():
            for p in self.adapters_dir.iterdir():
                if p.is_dir() and (p / "adapter_config.json").exists():
                    adapters.append(p.name)
        cores = []
        if self.models_dir.exists():
            for p in self.models_dir.iterdir():
                if p.is_dir() and p.name.startswith("core_"):
                    cores.append(p.name.replace("core_", ""))
        return {
            "ollama_model": OLLAMA_MODEL,
            "active_adapter": self._active_adapter,
            "adapters_available": adapters,
            "cores_consolidated": cores,
            "replay_total": (self.replay.stats().get("total", 0) if self.replay else 0),
            "episodic_total": (self.episodic.stats().get("total", 0) if self.episodic else 0),
        }


if __name__ == "__main__":
    core = Core()
    print("=== status ===")
    print(json.dumps(core.status(), ensure_ascii=False, indent=2))
    print("\n=== think ===")
    r = core.think("Что такое RSI?")
    print(json.dumps(r, ensure_ascii=False, indent=2)[:500])
