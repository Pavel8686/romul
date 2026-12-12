"""V4.0: проверка llm_instruct — generate и generate_rag."""
import sys
sys.path.insert(0, "scripts")
import llm_instruct as L

print("=== is_available() ===")
print(L.is_available())

print("\n=== generate() ===")
print(L.generate("Скажи: Romul v4.0 готов", max_tokens=30))

print("\n=== generate_rag() ===")
chunks = [
    "CAPM — модель оценки капитальных активов.",
    "Она связывает ожидаемую доходность с рыночным риском (бета).",
    "Формула: E(R) = Rf + β * (E(Rm) - Rf).",
]
print(L.generate_rag("Что такое CAPM?", chunks, max_tokens=120))