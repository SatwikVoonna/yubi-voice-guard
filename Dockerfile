FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml .
COPY src/ ./src/
COPY tests/ ./tests/

RUN pip install --no-cache-dir -e ".[dev]"

CMD ["sh", "-c", "python -m pytest -v tests/ && python -m src.pipeline"]
