FROM python:3.12-slim

# Минимальные зависимости для сборки некоторых пакетов
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем только файлы зависимостей сначала для кэширования слоёв
COPY requirements.txt /app/requirements.txt

# Устанавливаем зависимости
RUN python -m pip install --upgrade pip \
    && python -m pip install --no-cache-dir -r /app/requirements.txt

# Копируем проект
COPY . /app

# Лог-файл будет в корне контейнера; можно подключать как volume
VOLUME ["/app"]

ENV PYTHONUNBUFFERED=1

CMD ["python", "main.py"]
