FROM python:3.11-slim

WORKDIR /app

# 1) Системные пакеты: компилятор, git, cmake и ChromeDriver
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential \
      git \
      cmake \
      chromium-driver \
 && rm -rf /var/lib/apt/lists/*

# 2) Кэшируем установку pip-зависимостей:
#    копируем именно те файлы, из которых ставим библиотеки,
#    сохраняя поддиректории ML_MR_v1 и ML_MR_v1/ML
RUN mkdir -p ML_MR_v1/ML
COPY ML_MR_v1/requirements.txt      ML_MR_v1/requirements.txt
COPY ML_MR_v1/ML/requirements.txt   ML_MR_v1/ML/requirements.txt

RUN pip install --no-cache-dir \
      -r ML_MR_v1/requirements.txt \
      -r ML_MR_v1/ML/requirements.txt

# 3) Теперь — весь проект:
COPY . /app

# 4) Переменные среды
ENV CHROMEDRIVER_PATH=/usr/lib/chromium-browser/chromedriver
ENV DATA_DIR=/app/ML_MR_v1/data

# 5) Точка входа
CMD ["python", "telegram_bot.py"]
