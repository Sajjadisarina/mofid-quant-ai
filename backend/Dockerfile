FROM python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt
COPY backend/ .
COPY models/ /app/models/
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
