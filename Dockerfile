FROM python:3.12-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.12.6 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# uv.lock pins step-tracer from git; the slim base has no git client.
# tini keeps the worker off PID 1 so its SIGALRM deadline terminates it.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git ca-certificates tini \
    && rm -rf /var/lib/apt/lists/*

# The project build needs the readme and all packaged rubrics.
COPY pyproject.toml uv.lock README.md ./
COPY docs/*difficulty-rubric.md docs/mathematics-difficulty.md docs/chemistry-difficulty.md ./docs/
COPY src ./src

RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim

# The isolated-process watchdog uses ps to identify and monitor child processes.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends procps \
    && rm -rf /var/lib/apt/lists/*

ARG EDCRAFT_SOURCE_REVISION
LABEL org.opencontainers.image.revision=$EDCRAFT_SOURCE_REVISION
WORKDIR /app

COPY --from=build /app/.venv /app/.venv
COPY --from=build /usr/bin/tini /usr/local/bin/tini

RUN test "$(printf '%s' "$EDCRAFT_SOURCE_REVISION" | wc -c)" -eq 40 \
    && ! printf '%s' "$EDCRAFT_SOURCE_REVISION" | grep -q '[^0-9a-f]' \
    && printf '%s\n' "$EDCRAFT_SOURCE_REVISION" > /app/edcraft-validator-revision

RUN groupadd --system --gid 10001 worker \
    && useradd --system --uid 10001 --gid worker --home-dir /app \
        --no-create-home --shell /usr/sbin/nologin worker

USER worker

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1

RUN ps -o rss= -o lstart= -p "$$" >/dev/null

ENTRYPOINT ["/usr/local/bin/tini", "-g", "--"]
CMD ["python", "-m", "edcraft_validator.worker"]
