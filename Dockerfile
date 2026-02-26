FROM python:3.12-slim

WORKDIR /app

# System deps for requests / boto3
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

# Install Python dependencies directly (no editable install needed in container)
COPY pyproject.toml .
RUN pip install --no-cache-dir \
    "strands-agents>=0.1.0" \
    "strands-agents-tools>=0.1.0" \
    "boto3>=1.34.0" \
    "pydantic>=2.0.0" \
    "fastapi>=0.111.0" \
    "uvicorn[standard]>=0.29.0" \
    "requests>=2.31.0"

COPY . .

EXPOSE 5000

HEALTHCHECK --interval=15s --timeout=5s --retries=3 \
  CMD curl -sf http://localhost:5000/health || exit 1

CMD ["python", "webhook.py"]
