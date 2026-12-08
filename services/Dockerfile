# One image recipe for every Python service: docker build --build-arg SERVICE=booking -f services/Dockerfile .
FROM python:3.13-slim
ARG SERVICE
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 SERVICE=${SERVICE}
WORKDIR /app
COPY requirements/base.txt /tmp/base.txt
RUN pip install --no-cache-dir -r /tmp/base.txt
COPY libs/platform_common /opt/platform_common
RUN pip install --no-cache-dir /opt/platform_common
COPY services/${SERVICE}/${SERVICE}_service /app/${SERVICE}_service
RUN useradd --create-home app
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)" || exit 1
CMD ["sh", "-c", "exec uvicorn ${SERVICE}_service.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
