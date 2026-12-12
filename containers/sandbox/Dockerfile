FROM python:3.12-slim

# Устанавливаем pytest и hypothesis для тестирования
RUN pip install --no-cache-dir pytest hypothesis

# Создаём непривилегированного пользователя для безопасности
RUN useradd -m -s /bin/bash sandbox

# Рабочая директория
WORKDIR /app

# Переключаемся на непривилегированного пользователя
USER sandbox

# Точка входа: запуск pytest
ENTRYPOINT ["python", "-m", "pytest"]
