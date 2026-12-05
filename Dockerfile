FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml Makefile ./
COPY src ./src
COPY tests ./tests

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e ".[dev]"

CMD ["make", "run"]
