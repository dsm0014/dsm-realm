# dsm-realm: standard library only, no pip install. Pin the base by digest when building for the cluster.
FROM python:3.12-slim
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin realm
WORKDIR /app
COPY realm ./realm
COPY web ./web
USER 10001:10001
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 REALM_PORT=8080
EXPOSE 8080
CMD ["python3", "-I", "-m", "realm"]
