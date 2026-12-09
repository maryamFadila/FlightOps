FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    openssl \
    libssl3t64 \
    openssl-provider-legacy \
    libzstd1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -m pip uninstall -y setuptools

COPY main.py .

RUN useradd -m -u 1000 flightops_user && \
    chown -R flightops_user:flightops_user /app

USER flightops_user

EXPOSE 8000

CMD ["python", "main.py"]
