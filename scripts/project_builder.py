"""
project_builder.py
B23 — ProjectBuilder. Контейнер coding. Версия Romul v2.8.

Создание Python-проектов по ТЗ: структура, код, тесты, README.
"""

import sys
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from code_generator import CodeGenerator
from code_debugger import CodeDebugger, CodeRefactorer


# Шаблоны проектов
PROJECT_TEMPLATES = {
    "script": {
        "description": "Простой скрипт",
        "files": {
            "main.py": '"""\n{description}\n"""\n\n\ndef main():\n    """Главная функция."""\n    print("Hello from {name}!")\n\n\nif __name__ == "__main__":\n    main()\n',
            "README.md": "# {name}\n\n{description}\n\n## Запуск\n\n```bash\npython main.py\n```\n",
        },
        "requirements": [],
    },
    "parser": {
        "description": "Парсер сайтов",
        "files": {
            "main.py": '"""\n{description}\n"""\n\nimport requests\nfrom bs4 import BeautifulSoup\n\n\ndef parse(url):\n    """Парсит страницу."""\n    response = requests.get(url, timeout=10)\n    soup = BeautifulSoup(response.text, "html.parser")\n    return soup.title.string if soup.title else "No title"\n\n\nif __name__ == "__main__":\n    url = "https://example.com"\n    print(parse(url))\n',
            "README.md": "# {name}\n\n{description}\n\n## Установка\n\n```bash\npip install -r requirements.txt\n```\n\n## Запуск\n\n```bash\npython main.py\n```\n",
        },
        "requirements": ["requests", "beautifulsoup4"],
    },
    "data": {
        "description": "Обработка данных",
        "files": {
            "main.py": '"""\n{description}\n"""\n\nimport pandas as pd\n\n\ndef process(data):\n    """Обрабатывает данные."""\n    df = pd.DataFrame(data)\n    return df.describe()\n\n\nif __name__ == "__main__":\n    data = {{"a": [1, 2, 3], "b": [4, 5, 6]}}\n    print(process(data))\n',
            "README.md": "# {name}\n\n{description}\n\n## Установка\n\n```bash\npip install -r requirements.txt\n```\n\n## Запуск\n\n```bash\npython main.py\n```\n",
        },
        "requirements": ["pandas"],
    },
    "web": {
        "description": "Веб-приложение (Flask)",
        "files": {
            "app.py": '"""\n{description}\n"""\n\nfrom flask import Flask\n\napp = Flask(__name__)\n\n\n@app.route("/")\ndef index():\n    return "Hello from {name}!"\n\n\nif __name__ == "__main__":\n    app.run(debug=True)\n',
            "README.md": "# {name}\n\n{description}\n\n## Установка\n\n```bash\npip install -r requirements.txt\n```\n\n## Запуск\n\n```bash\npython app.py\n```\n",
        },
        "requirements": ["flask"],
    },
}


class ProjectBuilder:
    """Создатель Python-проектов."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.projects_dir = self.root / "projects"
        self.projects_dir.mkdir(exist_ok=True)
        self.generator = CodeGenerator(self.root)
        self.debugger = CodeDebugger()
        self.refactorer = CodeRefactorer()

    # =========================================================
    # Классификация ТЗ
    # =========================================================

    def _classify(self, description):
        """Определяет тип проекта по ТЗ."""
        desc_lower = description.lower()

        if any(w in desc_lower for w in ["парс", "сайт", "скрап", "bs4"]):
            return "parser"
        elif any(w in desc_lower for w in ["данн", "pandas", "csv", "анализ"]):
            return "data"
        elif any(w in desc_lower for w in ["веб", "сайт", "flask", "api", "сервер"]):
            return "web"
        else:
            return "script"

    # =========================================================
    # Создание проекта
    # =========================================================

    def create(self, name, description, project_type=None):
        """
        Создаёт проект.
        name: имя проекта (латиница).
        description: описание.
        project_type: script/parser/data/web (если None — авто).
        """
        print(f"\nСоздание проекта: {name}")
        print(f"  Описание: {description}")

        # Классификация
        if project_type is None:
            project_type = self._classify(description)
        print(f"  Тип: {project_type}")

        template = PROJECT_TEMPLATES.get(project_type)
        if not template:
            return {"error": f"Неизвестный тип: {project_type}"}

        # Создаём папку
        project_dir = self.projects_dir / name
        if project_dir.exists():
            print(f"  ⚠️  Папка уже существует: {project_dir}")
        project_dir.mkdir(parents=True, exist_ok=True)

        # Генерируем файлы
        files_created = []
        for filename, content in template["files"].items():
            file_path = project_dir / filename
            content = content.format(name=name, description=description)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            files_created.append(filename)
            print(f"  Создан: {filename}")

        # requirements.txt
        if template["requirements"]:
            req_path = project_dir / "requirements.txt"
            with open(req_path, "w", encoding="utf-8") as f:
                f.write("\n".join(template["requirements"]) + "\n")
            files_created.append("requirements.txt")
            print(f"  Создан: requirements.txt")

        # Тесты
        tests_dir = project_dir / "tests"
        tests_dir.mkdir(exist_ok=True)
        test_file = tests_dir / "test_main.py"
        test_content = '"""Тесты."""\n\n\ndef test_example():\n    """Пример теста."""\n    assert True\n'
        with open(test_file, "w", encoding="utf-8") as f:
            f.write(test_content)
        files_created.append("tests/test_main.py")
        print(f"  Создан: tests/test_main.py")

        # Рефакторинг
        print(f"\n  Рефакторинг...")
        for filename in files_created:
            if filename.endswith(".py"):
                file_path = project_dir / filename
                code = file_path.read_text(encoding="utf-8")
                ref = self.refactorer.full_refactor(code)
                if ref.get("changed"):
                    file_path.write_text(ref["final"], encoding="utf-8")
                    print(f"    Улучшен: {filename}")

        # Проверка синтаксиса
        print(f"\n  Проверка синтаксиса...")
        errors = []
        for filename in files_created:
            if filename.endswith(".py"):
                file_path = project_dir / filename
                code = file_path.read_text(encoding="utf-8")
                try:
                    import ast
                    ast.parse(code)
                except SyntaxError as e:
                    errors.append(f"{filename}: {e}")

        if errors:
            print(f"  ❌ Ошибки: {errors}")
        else:
            print(f"  ✅ Все файлы валидны")

        return {
            "name": name,
            "description": description,
            "type": project_type,
            "path": str(project_dir),
            "files": files_created,
            "errors": errors,
            "created": datetime.now().isoformat(),
        }

    # =========================================================
    # Список проектов
    # =========================================================

    def list_projects(self):
        """Список всех созданных проектов."""
        projects = []
        for p in self.projects_dir.iterdir():
            if p.is_dir():
                files = list(p.rglob("*"))
                projects.append({
                    "name": p.name,
                    "files": len([f for f in files if f.is_file()]),
                })
        return projects


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест ProjectBuilder")
    print("=" * 60)

    builder = ProjectBuilder()

    # Тестовые проекты
    tests = [
        ("hello_world", "Простой скрипт приветствия", "script"),
        ("site_parser", "Скрипт для парсинга сайта", "parser"),
        ("data_analysis", "Анализ данных через pandas", "data"),
        ("simple_web", "Веб-приложение на Flask", "web"),
    ]

    for name, desc, ptype in tests:
        result = builder.create(name, desc, ptype)
        print(f"\n  Итог: {result.get('path')}")
        print(f"  Файлов: {len(result.get('files', []))}")

    # Список проектов
    print("\n" + "=" * 60)
    print("Созданные проекты:")
    for p in builder.list_projects():
        print(f"  - {p['name']} ({p['files']} файлов)")

    print()
    print("=" * 60)
    print("ProjectBuilder работает.")
    print("=" * 60)