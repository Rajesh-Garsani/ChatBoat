FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml /app/
RUN python -m pip install --upgrade pip && pip install ".[dev]"
COPY . /app
RUN useradd --create-home --uid 10001 crawler && chown -R crawler:crawler /app
USER crawler
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
