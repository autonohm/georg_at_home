FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir fastapi uvicorn \
    && pip install --no-cache-dir git+https://github.com/pib-rocks/pib-sdk

WORKDIR /app
COPY server.py .

# Build bricht sofort ab, wenn das SDK nicht importierbar ist
RUN python -c "import pib_sdk.control; print('pib_sdk ok')"

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]