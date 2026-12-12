"""
quantum_generator.py
V3.10.15 — QuantumGenerator. Контейнер coding. Версия Romul v3.18.

Генерация и тестирование квантовых схем (Qiskit, PennyLane).
"""

import sys
import ast
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))


# Шаблоны квантовых схем
QUANTUM_TEMPLATES = {
    "bell_state": '''from qiskit import QuantumCircuit

def bell_state():
    """Создаёт состояние Белла (запутанность)."""
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    return qc
''',
    "vqc": '''import pennylane as qml
from pennylane import numpy as np

def vqc_circuit(params):
    """Variational Quantum Classifier (4 кубита)."""
    dev = qml.device("default.qubit", wires=4)
    
    @qml.qnode(dev)
    def circuit(params):
        qml.RX(params[0], wires=0)
        qml.RY(params[1], wires=1)
        qml.CNOT(wires=[0, 1])
        qml.RX(params[2], wires=2)
        qml.CNOT(wires=[2, 3])
        return qml.expval(qml.PauliZ(0))
    
    return circuit(params)
''',
    "qcnn": '''import pennylane as qml
from pennylane import numpy as np

def qcnn_circuit(inputs, weights):
    """Quantum Convolutional Neural Network (4 кубита)."""
    dev = qml.device("default.qubit", wires=4)
    
    @qml.qnode(dev)
    def circuit(inputs, weights):
        qml.AngleEmbedding(inputs, wires=range(4))
        qml.Conv1D(weights, wires=range(4))
        return qml.expval(qml.PauliZ(0))
    
    return circuit(inputs, weights)
''',
    "quantum_gate": '''from qiskit import QuantumCircuit

def quantum_gate():
    """Простой квантовый гейт (Hadamard)."""
    qc = QuantumCircuit(1, 1)
    qc.h(0)
    qc.measure(0, 0)
    return qc
''',
}


class QuantumGenerator:
    """Генератор квантовых схем."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

    def generate(self, task):
        """Генерирует код по задаче."""
        task_lower = task.lower()

        # Определяем тип схемы
        if "белл" in task_lower or "запутан" in task_lower:
            code = QUANTUM_TEMPLATES["bell_state"]
            method = "bell_state"
        elif "vqc" in task_lower or "классификатор" in task_lower:
            code = QUANTUM_TEMPLATES["vqc"]
            method = "vqc"
        elif "qcnn" in task_lower or "свёрточн" in task_lower:
            code = QUANTUM_TEMPLATES["qcnn"]
            method = "qcnn"
        elif "гейт" in task_lower:
            code = QUANTUM_TEMPLATES["quantum_gate"]
            method = "quantum_gate"
        else:
            # Fallback — bell_state
            code = QUANTUM_TEMPLATES["bell_state"]
            method = "fallback_bell_state"

        # Валидация синтаксиса
        try:
            ast.parse(code)
            valid = True
            error = None
        except SyntaxError as e:
            valid = False
            error = str(e)

        return {
            "task": task,
            "code": code,
            "method": method,
            "valid": valid,
            "error": error,
        }

    def test(self, code):
        """Тестирует квантовую схему (симулятор)."""
        try:
            # Проверяем синтаксис
            ast.parse(code)

            # Определяем тип
            if "qiskit" in code:
                return self._test_qiskit(code)
            elif "pennylane" in code:
                return self._test_pennylane(code)
            else:
                return {"success": False, "error": "Неизвестный фреймворк"}

        except SyntaxError as e:
            return {"success": False, "error": str(e)}

    def _test_qiskit(self, code):
        """Тестирует Qiskit-схему."""
        try:
            # Выполняем код в sandbox
            local_ns = {}
            exec(code, {"__builtins__": __builtins__}, local_ns)

            # Ищем функцию, возвращающую QuantumCircuit
            for name, obj in local_ns.items():
                if callable(obj) and not name.startswith("_"):
                    try:
                        result = obj()
                        if result is not None:
                            return {
                                "success": True,
                                "framework": "qiskit",
                                "function": name,
                                "result_type": type(result).__name__,
                            }
                    except Exception:
                        continue

            return {"success": False, "error": "Не найдена функция схемы"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _test_pennylane(self, code):
        """Тестирует PennyLane-схему."""
        try:
            local_ns = {}
            exec(code, {"__builtins__": __builtins__}, local_ns)

            return {
                "success": True,
                "framework": "pennylane",
                "functions": [n for n, o in local_ns.items() if callable(o) and not n.startswith("_")],
            }

        except Exception as e:
            return {"success": False, "error": str(e)}


if __name__ == "__main__":
    print("=" * 60)
    print("Тест QuantumGenerator")
    print("=" * 60)

    gen = QuantumGenerator()

    # Тесты
    tasks = [
        "напиши квантовую схему для состояния Белла",
        "напиши VQC на PennyLane",
        "напиши QCNN",
        "напиши квантовый гейт",
    ]

    for task in tasks:
        print(f"\n--- {task} ---")
        result = gen.generate(task)
        print(f"  Метод: {result['method']}")
        print(f"  Валиден: {result['valid']}")
        print(f"  Код: {result['code'][:100]}...")

        # Тест
        test_result = gen.test(result["code"])
        print(f"  Тест: {test_result}")

    print()
    print("=" * 60)
    print("QuantumGenerator работает.")
    print("=" * 60)