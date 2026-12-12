"""
code_reader.py
B20 — CodeReader. Контейнер coding. Версия Romul v2.5.

Чтение Python-кода через AST: функции, классы, импорты.
"""

import sys
import ast
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


class CodeReader:
    """Читатель Python-кода."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)

    # =========================================================
    # Парсинг
    # =========================================================

    def parse_file(self, path):
        """Парсит Python-файл и извлекает структуру."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {path}")

        with open(path, "r", encoding="utf-8") as f:
            code = f.read()

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {"error": f"Синтаксическая ошибка: {e}"}

        structure = {
            "file": path.name,
            "path": str(path),
            "lines": len(code.splitlines()),
            "imports": [],
            "functions": [],
            "classes": [],
            "docstring": ast.get_docstring(tree),
        }

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    structure["imports"].append({
                        "module": alias.name,
                        "alias": alias.asname,
                    })
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    structure["imports"].append({
                        "module": node.module,
                        "name": alias.name,
                        "alias": alias.asname,
                    })
            elif isinstance(node, ast.FunctionDef):
                structure["functions"].append({
                    "name": node.name,
                    "args": [a.arg for a in node.args.args],
                    "docstring": ast.get_docstring(node),
                    "lineno": node.lineno,
                })
            elif isinstance(node, ast.ClassDef):
                methods = [
                    n.name for n in node.body
                    if isinstance(n, ast.FunctionDef)
                ]
                structure["classes"].append({
                    "name": node.name,
                    "methods": methods,
                    "docstring": ast.get_docstring(node),
                    "lineno": node.lineno,
                })

        # Классификация сложности
        structure["complexity"] = self._estimate_complexity(structure)

        return structure

    def _estimate_complexity(self, structure):
        """Оценка сложности кода."""
        n_functions = len(structure["functions"])
        n_classes = len(structure["classes"])
        n_lines = structure["lines"]

        if n_lines < 50 and n_functions < 5 and n_classes < 2:
            return "simple"
        elif n_lines < 200 and n_functions < 20:
            return "medium"
        else:
            return "complex"

    # =========================================================
    # Загрузка в VectorStore
    # =========================================================

    def ingest_file(self, path, source_name=None):
        """Читает файл и загружает в VectorStore."""
        path = Path(path)
        if source_name is None:
            source_name = path.stem

        print(f"\nЧтение: {path.name}")
        structure = self.parse_file(path)

        if "error" in structure:
            print(f"  Ошибка: {structure['error']}")
            return None

        print(f"  Строк:      {structure['lines']}")
        print(f"  Функций:    {len(structure['functions'])}")
        print(f"  Классов:    {len(structure['classes'])}")
        print(f"  Импортов:   {len(structure['imports'])}")
        print(f"  Сложность:  {structure['complexity']}")

        # Создаём chunks для VectorStore
        chunks = []

        # Каждая функция — отдельный chunk
        for func in structure["functions"]:
            text = f"Функция {func['name']}({', '.join(func['args'])})"
            if func["docstring"]:
                text += f": {func['docstring']}"
            chunks.append(text)

        # Каждый класс — отдельный chunk
        for cls in structure["classes"]:
            text = f"Класс {cls['name']} с методами: {', '.join(cls['methods'])}"
            if cls["docstring"]:
                text += f": {cls['docstring']}"
            chunks.append(text)

        # Общее описание
        if not chunks:
            chunks.append(f"Файл {source_name}: {structure['lines']} строк")

        # Метаданные
        metadatas = []
        for i, chunk in enumerate(chunks):
            metadatas.append({
                "source": source_name,
                "file": path.name,
                "type": "code",
                "language": "python",
                "complexity": structure["complexity"],
                "chunk_index": i,
                "created": datetime.now().isoformat(),
            })

        ids = [f"code_{source_name}_{i:03d}" for i in range(len(chunks))]

        print(f"  Загрузка в knowledge_coding...")
        self.vstore.add_documents(
            documents=chunks,
            metadatas=metadatas,
            ids=ids,
            collection="knowledge_coding",
        )
        print(f"  ✅ Загружено {len(chunks)} chunks")

        return structure

    # =========================================================
    # Анализ нескольких файлов
    # =========================================================

    def ingest_directory(self, directory, pattern="*.py"):
        """Читает все .py файлы в директории."""
        directory = Path(directory)
        files = list(directory.glob(pattern))

        print(f"\nНайдено {len(files)} файлов в {directory}")

        results = []
        for f in files:
            r = self.ingest_file(f)
            if r:
                results.append(r)

        return results


if __name__ == "__main__":
    print("=" * 60)
    print("Тест CodeReader")
    print("=" * 60)

    reader = CodeReader()

    # Тестовый код
    test_code = '''
"""Модуль с примерами."""

import os
from pathlib import Path


def hello(name):
    """Приветствие."""
    return f"Привет, {name}"


class Greeter:
    """Класс приветствия."""

    def __init__(self, name):
        self.name = name

    def greet(self):
        return hello(self.name)
'''

    test_file = Path(__file__).resolve().parent.parent / "data" / "test_code.py"
    test_file.parent.mkdir(exist_ok=True)
    test_file.write_text(test_code, encoding="utf-8")

    # Парсим
    structure = reader.parse_file(test_file)
    print("\n--- Структура ---")
    print(json.dumps(structure, ensure_ascii=False, indent=2))

    # Загружаем
    reader.ingest_file(test_file, source_name="test_code")

    # Проверяем поиск
    print("\n--- Поиск в knowledge_coding ---")
    for q in ["функция приветствия", "класс Greeter", "работа с файлами"]:
        results = reader.vstore.search(q, n_results=2, collection="knowledge_coding")
        print(f"\n  Запрос: {q!r}")
        for r in results:
            print(f"    [{r['distance']:.3f}] {r['document'][:80]}")

    print()
    print("=" * 60)
    print("CodeReader работает.")
    print("=" * 60)