# Stage 1: Build Next.js standalone frontend
FROM node:22-bookworm-slim AS frontend-builder

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV BACKEND_API_URL=http://127.0.0.1:8000

RUN npm run build


# Stage 2: Combined runtime (FastAPI backend + Next.js standalone frontend)
FROM python:3.12-slim-bookworm AS runtime

ENV TZ=Asia/Bangkok \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    BACKEND_API_URL=http://127.0.0.1:8000

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata libstdc++6 \
    && ln -snf /usr/share/zoneinfo/Asia/Bangkok /etc/localtime \
    && echo "Asia/Bangkok" > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

# Copy Node.js runtime binary from Stage 1 (matching Debian Bookworm libc)
COPY --from=frontend-builder /usr/local/bin/node /usr/local/bin/node

WORKDIR /app

# Install Python backend dependencies
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Create non-root application user
RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --home-dir /app --shell /usr/sbin/nologin appuser

# Copy backend source and migrations
COPY --chown=appuser:appuser backend/app /app/backend/app
COPY --chown=appuser:appuser backend/alembic /app/backend/alembic
COPY --chown=appuser:appuser backend/alembic.ini /app/backend/alembic.ini

# Copy Next.js standalone build output
COPY --from=frontend-builder --chown=appuser:appuser /build/frontend/.next/standalone/ /app/frontend/
COPY --from=frontend-builder --chown=appuser:appuser /build/frontend/.next/static/ /app/frontend/.next/static/
COPY --from=frontend-builder --chown=appuser:appuser /build/frontend/public/ /app/frontend/public/

# Copy container entrypoint
COPY --chown=appuser:appuser docker/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

USER appuser

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python3 -c "import urllib.request; \
r1 = urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3); \
r2 = urllib.request.urlopen('http://127.0.0.1:3000/login', timeout=3); \
assert r1.status == 200 and r2.status == 200"

ENTRYPOINT ["/app/entrypoint.sh"]
