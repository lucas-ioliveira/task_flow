FROM python:3.12-slim-bookworm
LABEL maintainer="Lucas Oliveira"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 1000 --shell /bin/bash appuser

COPY --chown=appuser:appuser . /app
RUN chmod +x /app/entrypoint.sh

USER appuser

EXPOSE 8005

ENTRYPOINT ["/app/entrypoint.sh"]
