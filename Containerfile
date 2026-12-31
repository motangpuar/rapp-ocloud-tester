# rApp image. Built by `make build`, deployed by the chart in deploy/chart. Holds no secrets.
FROM ghcr.io/astral-sh/uv:0.13.12 AS uv

FROM docker.io/library/python:3.12-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

FROM docker.io/library/python:3.12-slim
# ssh client for the adb machine
RUN apt-get update && apt-get install -y --no-install-recommends openssh-client \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /app
# The app writes rapp.db, test_results/ and test_cases/ in its working directory
COPY test_cases ./test_cases
RUN useradd -m -u 1000 rapp && mkdir -p test_results logs && chown -R rapp:rapp /app
USER rapp
EXPOSE 5000
CMD ["rapp-tester"]
