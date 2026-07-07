FROM python:3.10-slim

WORKDIR /app

RUN pip install --no-cache-dir hatchling

COPY pyproject.toml README.md ./
COPY packages ./packages
COPY apps/api ./apps/api
COPY apps/bot ./apps/bot

RUN pip install --no-cache-dir -e .

ENV PYTHONPATH=/app/packages:/app/apps/api:/app/apps/bot

CMD ["python", "-m", "portfolio_bot"]
