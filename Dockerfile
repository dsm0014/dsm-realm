# dsm-realm: standard library only, no pip install. Pin the base by digest when building for the cluster.
FROM python:3.12-slim
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin realm
WORKDIR /app
COPY realm ./realm
COPY web ./web
USER 10001:10001
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 REALM_LISTEN_PORT=8080
EXPOSE 8080
# -E and -s ignore PYTHON* variables and the user site; -u and -B replace PYTHONUNBUFFERED and PYTHONDONTWRITEBYTECODE, which -E would ignore.
# Not -I: isolated mode drops the working directory from sys.path, so "-m realm" cannot find /app/realm (the image then exits at once).
CMD ["python3", "-E", "-s", "-u", "-B", "-m", "realm"]
