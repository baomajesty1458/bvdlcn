# Bước 1: build giao diện React
FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Bước 2: ảnh chạy, chỉ có Python và bản build
FROM python:3.12-slim
# App dùng giờ hệ thống để tính hạn (72 giờ, ngày trên biểu mẫu)
ENV TZ=Asia/Ho_Chi_Minh PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
# Bỏ phần "# Dev" (pytest, httpx)
RUN sed '/^# Dev/,$d' requirements.txt > /tmp/req.txt && pip install --no-cache-dir -r /tmp/req.txt && rm /tmp/req.txt
COPY server.py ./
COPY src/ src/
COPY scripts/ scripts/
COPY config/ config/
COPY --from=web /web/dist web/dist
RUN mkdir data projects && chown 1000:1000 data projects
USER 1000:1000
EXPOSE 8600
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8600/', timeout=4)"]
# 0.0.0.0 là trong container; compose chỉ mở cổng ra 127.0.0.1 của máy chủ
CMD ["python", "server.py", "--host", "0.0.0.0"]
