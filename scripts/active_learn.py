"""
active_learn.py
Блок 14 — Active Learning. Контейнер meta. Версия Romul v1.0.

Демонстрация: Romul запрашивает данные, где его уверенность низкая.
"""
import torch
import torch.nn as nn
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


class RomulMLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Flatten(),
            nn.Linear(28 * 28, 128), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(128, 64), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(64, 10),
        )
    def forward(self, x):
        return self.net(x)


if __name__ == "__main__":
    print("=" * 60)
    print("Active Learning Romul")
    print("=" * 60)
    print()

    device = torch.device("cpu")
    model = RomulMLP().to(device)
    model.load_state_dict(torch.load(
        Path(__file__).resolve().parent.parent / "models" / "v0.5" / "best.pt",
        map_location=device
    ))
    model.eval()

    # Загружаем несколько примеров MNIST
    from torchvision import datasets, transforms
    transform = transforms.Compose([transforms.ToTensor(),
                                     transforms.Normalize((0.1307,), (0.3081,))])
    test_ds = datasets.MNIST(
        Path(__file__).resolve().parent.parent / "data" / "mnist",
        train=False, download=False, transform=transform
    )

    # Ищем примеры с низкой уверенностью
    uncertain = []
    confident = []

    with torch.no_grad():
        for i in range(200):
            x, y = test_ds[i]
            logits = model(x.unsqueeze(0))
            probs = torch.softmax(logits, dim=-1)[0]
            max_prob, pred = probs.max(0)

            if max_prob.item() < 0.6:
                uncertain.append({
                    "index": i,
                    "true": y,
                    "pred": pred.item(),
                    "confidence": round(max_prob.item(), 3),
                })
            else:
                confident.append({
                    "index": i,
                    "true": y,
                    "pred": pred.item(),
                    "confidence": round(max_prob.item(), 3),
                })

    print(f"Проверено: 200 примеров")
    print(f"Уверенных: {len(confident)}")
    print(f"Неуверенных: {len(uncertain)}")
    print()

    if uncertain:
        print("Romul просит больше таких примеров:")
        for u in uncertain[:5]:
            print(f"  #{u['index']}: истина={u['true']}, "
                  f"предсказано={u['pred']}, conf={u['confidence']}")
    else:
        print("Romul уверен во всех примерах.")

    print()
    print("=" * 60)
    print("Active Learning работает.")
    print("=" * 60)