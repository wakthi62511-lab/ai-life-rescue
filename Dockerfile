FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY frontend frontend
RUN mkdir -p workspace_files && useradd --create-home alr && chown -R alr:alr /app
USER alr
EXPOSE 8000
# Local-only by default. Publishing the port / setting ALR_HOST=0.0.0.0 exposes
# the app on your network — only do that behind HTTPS + auth, with approval.
CMD ["sh","-c","python -m uvicorn backend.main:app --host ${ALR_HOST:-127.0.0.1} --port ${PORT:-8000}"]
