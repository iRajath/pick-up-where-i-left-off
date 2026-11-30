FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 espeak-ng \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY scripts/download_model.py ./scripts/
RUN python scripts/download_model.py /app/model
ENV HF_HUB_OFFLINE=1 HANDOFF_DATA_DIR=/data
RUN useradd --system --uid 10001 handoff && mkdir /data && chown handoff /data
COPY app.py handoff.py ./
COPY static/ ./static/
USER handoff
EXPOSE 3000
CMD ["gunicorn", "--bind=0.0.0.0:3000", "--workers=1", "--threads=4", "--timeout=90", "app:app"]
