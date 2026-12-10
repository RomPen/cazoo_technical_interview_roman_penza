# Runs the heatwaves pipeline (default) or the dashboard. Mount the data directory at /app/data:
#   docker run --rm -v "$PWD/data:/app/data" heatwaves
#   docker run --rm -p 8501:8501 -v "$PWD/data:/app/data" heatwaves dashboard
# On Databricks none of this is needed: the package is built as a wheel and run as a job task on a
# cluster that already provides Spark and Java.

FROM ghcr.io/astral-sh/uv:0.11.16 AS uv

FROM python:3.13-slim-trixie

# Spark runs on the JVM; procps provides `ps`, which Spark's launch scripts call.
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-21-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first, so code changes do not reinstall them. The cache mount keeps uv's download
# cache out of the image while still reusing it between builds.
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project

COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev

# The app only needs to write to the mounted data directory; the code and venv stay root-owned.
RUN useradd --create-home --uid 1000 app && mkdir -p data && chown app data
USER app

ENV PATH="/app/.venv/bin:$PATH"
COPY --chmod=755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["pipeline"]
EXPOSE 8501
