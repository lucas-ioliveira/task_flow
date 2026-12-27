FROM python:3.12-slim-bullseye
LABEL maintainer="Lucas Oliveira"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends make pkg-config gcc default-libmysqlclient-dev python3-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --shell /bin/bash appuser

COPY --chown=appuser:appuser . /app
RUN chmod +x /app/entrypoint.sh

USER appuser

EXPOSE 8005

ENTRYPOINT ["/app/entrypoint.sh"]
