FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN groupadd -g 10001 aero && useradd -m -u 10001 -g aero aero
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=aero:aero app.py engine.py index.html ./
COPY --chown=aero:aero aerodynamics ./aerodynamics
USER aero
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/healthz',timeout=2)"
CMD ["python", "app.py", "--host", "0.0.0.0"]

FROM base AS dev
USER root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --chown=aero:aero tests ./tests
USER aero
RUN python -m unittest discover -s tests -v

FROM base AS runtime
