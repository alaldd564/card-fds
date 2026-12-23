FROM python:3.13-slim-bookworm

# LightGBM이 쓰는 OpenMP
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv==0.11.32

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --no-install-project

COPY src ./src
COPY artifacts ./artifacts
RUN uv sync --locked --no-default-groups --no-editable

RUN useradd --create-home app
USER app

ENV FDS_ARTIFACTS=/app/artifacts PATH=/app/.venv/bin:$PATH
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --start-period=20s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]
CMD ["uvicorn", "fds.api:app", "--host", "0.0.0.0", "--port", "8000"]
