"""
load_romul_xor.py
Проверка: загрузить сохранённую модель и сделать предсказание.
Демонстрация: мозг Romul живёт в файле .pt.
"""
import torch
import torch.nn as nn

class RomulXOR(nn.Module):
    def __init__(self):
        super().__init__()
        self.hidden = nn.Linear(2, 4)
        self.output = nn.Linear(4, 1)
        self.activation = nn.Sigmoid()
    def forward(self, x):
        x = self.activation(self.hidden(x))
        x = self.activation(self.output(x))
        return x

# Создаём «пустую» модель и загружаем в неё веса
model = RomulXOR()
model.load_state_dict(torch.load("models/v0.4/romul_xor.pt"))
model.eval()

X = torch.tensor([[0.,0.],[0.,1.],[1.,0.],[1.,1.]])
with torch.no_grad():
    y_pred = model(X)

print("Romul восстановлен из файла:")
for i in range(len(X)):
    print(f"  x={X[i].tolist()} -> {y_pred[i,0].item():.4f}")
print("\nМозг Romul v0.4 успешно загружен из models/v0.4/romul_xor.pt")