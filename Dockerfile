FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements-lock.txt ./
RUN pip install --no-cache-dir -r requirements-lock.txt

COPY . .
RUN pip install --no-cache-dir -e .

ENV STORAGE_PATH=/app/data
ENV LOG_LEVEL=INFO

ENTRYPOINT ["fleet-ops"]

