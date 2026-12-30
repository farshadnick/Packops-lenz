FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN groupadd -g 10001 packterm && useradd --system -u 10001 -g packterm packterm && mkdir /data && chown packterm:packterm /data
WORKDIR /app
COPY --chown=10001:10001 auth_app.py course_app.py bank.json lessons.json ./
COPY --chown=10001:10001 static/ ./static/
COPY --chown=10001:10001 fetch_brand_assets.py ./
# Use authorized local copies if supplied; otherwise retrieve exact bytes from PackOps Lab.
RUN python fetch_brand_assets.py
USER 10001:10001
EXPOSE 8000
CMD ["python", "auth_app.py"]
