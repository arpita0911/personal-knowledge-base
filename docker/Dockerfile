# Optional: the app in a container (CPU only). The normal route on Windows is scripts\setup_windows.ps1; use this only if you prefer Docker.
# Build from the project root:  docker compose -f docker/compose.yaml up --build
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
# CPU-only PyTorch keeps the image far smaller than the default (CUDA) wheel.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml ./
COPY src/ ./src/
COPY eval/ ./eval/
RUN pip install --no-cache-dir -e .
COPY --from=web /web/dist ./frontend/dist
ENV PKB_HOST=0.0.0.0 PKB_DATA_DIR=/data PKB_LOG_DIR=/data/logs
EXPOSE 8000
CMD ["python", "-m", "pkb", "serve"]
