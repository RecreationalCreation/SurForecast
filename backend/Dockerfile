FROM python:3.11-slim

# System deps (curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl build-essential && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy pyproject first for better layer caching
COPY pyproject.toml /app/pyproject.toml
COPY app /app/app

# Install uv (Astral) and build tools, then install the package with uv pip.
RUN pip install --no-cache-dir uv build wheel && \
    uv pip install --no-cache-dir .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]