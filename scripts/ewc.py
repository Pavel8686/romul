# G:\Romul\scripts\ewc.py
"""EWC — Elastic Weight Consolidation (Kirkpatrick et al., 2017).

Защита важных весов от изменения при fine-tuning.
loss_total = loss_new + (λ/2) * Σ F_i * (θ_i - θ*_i)²

F_i — Fisher information (важность веса i).
θ*_i — старое значение веса.
λ — коэффициент (1000–10000).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn

_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


class EWC:
    """Elastic Weight Consolidation.

    Usage:
        ewc = EWC(model, dataloader, device="cpu")  # compute Fisher
        # ... fine-tuning с ewc.loss(...) ...
        ewc.save("models/ewc_finance.pt")
        # потом:
        ewc2 = EWC.load("models/ewc_finance.pt", model)
        loss = ewc2.loss(model)
    """

    def __init__(self, model: nn.Module, dataloader=None, device: str = "cpu",
                 fisher_samples: int = 100):
        self.device = device
        self.fisher: dict[str, torch.Tensor] = {}
        self.old_params: dict[str, torch.Tensor] = {}

        # Compute Fisher (если dataloader дан)
        if dataloader is not None:
            self.compute_fisher(model, dataloader, fisher_samples=fisher_samples)

        # Сохранить старые параметры
        for name, param in model.named_parameters():
            if param.requires_grad:  # только trainable (LoRA)
                self.old_params[name] = param.data.clone().detach()

    def compute_fisher(self, model: nn.Module, dataloader, fisher_samples: int = 100):
        """Вычислить Fisher information: F_i = E[(∂ log p(y|x) / ∂θ_i)²]."""
        model.eval()
        model.to(self.device)
        fisher = {name: torch.zeros_like(param)
                  for name, param in model.named_parameters() if param.requires_grad}

        count = 0
        for batch in dataloader:
            if count >= fisher_samples:
                break
            model.zero_grad()
            try:
                # V4.21.2: универсальный вызов (MLP / HF)
                if isinstance(batch, dict):
                    # HF: input_ids, attention_mask, labels
                    batch_gpu = {k: v.to(self.device) if hasattr(v, "to") else v
                                 for k, v in batch.items()}
                    outputs = model(**batch_gpu)
                    loss = outputs.loss if hasattr(outputs, "loss") else outputs[0]
                else:
                    # MLP: (x, y) — последний элемент labels
                    batch_gpu = tuple(v.to(self.device) if hasattr(v, "to") else v
                                      for v in batch)
                    if len(batch_gpu) >= 2:
                        outputs = model(batch_gpu[0], batch_gpu[-1])
                    else:
                        outputs = model(batch_gpu[0])
                    if hasattr(outputs, "loss"):
                        loss = outputs.loss
                    elif isinstance(outputs, tuple):
                        loss = outputs[0] if len(outputs) > 0 else outputs
                    else:
                        loss = outputs
            except Exception as e:
                print(f"[EWC] forward error: {e}")
                continue
            if loss is None or not hasattr(loss, "backward"):
                print(f"[EWC] no loss: {type(loss)}")
                continue
            loss.backward()

            for name, param in model.named_parameters():
                if param.requires_grad and param.grad is not None:
                    fisher[name] += param.grad.data.pow(2)
            count += 1

        for name in fisher:
            fisher[name] /= max(count, 1)
        self.fisher = fisher

    def loss(self, model: nn.Module, lam: float = 1000.0) -> torch.Tensor:
        """EWC-потеря: (λ/2) * Σ F_i * (θ_i - θ*_i)²."""
        if not self.fisher:
            return torch.tensor(0.0, device=self.device)
        ewc_loss = torch.tensor(0.0, device=self.device)
        for name, param in model.named_parameters():
            if name in self.fisher and name in self.old_params:
                F = self.fisher[name].to(self.device)
                old = self.old_params[name].to(self.device)
                ewc_loss += (F * (param - old).pow(2)).sum()
        return (lam / 2.0) * ewc_loss

    def save(self, path: str):
        """Сохранить Fisher + старые параметры."""
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        data = {
            "fisher": {k: v.cpu() for k, v in self.fisher.items()},
            "old_params": {k: v.cpu() for k, v in self.old_params.items()},
        }
        torch.save(data, path)
        print(f"[EWC] saved: {path}")

    @classmethod
    def load(cls, path: str, model: nn.Module, device: str = "cpu") -> "EWC":
        """Загрузить Fisher + старые параметры."""
        data = torch.load(path, map_location=device, weights_only=False)
        ewc = cls(model, dataloader=None, device=device)  # без compute_fisher
        ewc.fisher = data["fisher"]
        ewc.old_params = data["old_params"]
        print(f"[EWC] loaded: {path} ({len(ewc.fisher)} tensors)")
        return ewc

    def stats(self) -> dict:
        if not self.fisher:
            return {"n_tensors": 0}
        total = sum(v.numel() for v in self.fisher.values())
        mean_f = sum(v.mean().item() * v.numel() for v in self.fisher.values()) / total
        max_f = max(v.max().item() for v in self.fisher.values())
        return {
            "n_tensors": len(self.fisher),
            "n_params": total,
            "mean_fisher": round(mean_f, 6),
            "max_fisher": round(max_f, 6),
        }


if __name__ == "__main__":
    print("[EWC] module loaded. No model — только проверка импорта.")
