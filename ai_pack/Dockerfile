# AI Money Pack — هیچ وابستگی بیرونی لازم نیست
FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV PACK_HOST=0.0.0.0 PACK_PORT=8099 PYTHONUNBUFFERED=1
EXPOSE 8099
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8099/api/health',timeout=3)"
CMD ["python3", "server.py"]
