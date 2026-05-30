FROM python:3.10-slim

WORKDIR /app

RUN pip install --no-cache-dir hatchling

COPY pyproject.toml README.md ./
COPY packages ./packages
COPY apps/api ./apps/api

RUN pip install --no-cache-dir -e .

ENV PYTHONPATH=/app/packages:/app/apps/api

EXPOSE 8000

CMD ["uvicorn", "portfolio_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
