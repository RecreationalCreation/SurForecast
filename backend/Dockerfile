FROM python:3.11-slim

# System deps (curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl build-essential && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy pyproject first for better layer caching
COPY pyproject.toml /app/pyproject.toml
COPY app /app/app

# Create a venv, upgrade pip, install build tools and then install the package inside the venv
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip && \
    /opt/venv/bin/pip install --no-cache-dir build wheel && \
    /opt/venv/bin/pip install --no-cache-dir . && \
    rm -rf /root/.cache/pip

# Ensure runtime PATH uses the venv
ENV PATH="/opt/venv/bin:$PATH"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]