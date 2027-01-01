FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY pyproject.toml README.md LICENSE models.yaml ./
COPY src ./src
RUN pip install --no-cache-dir ".[cloud]"
COPY data/recipes.db.xz ./data/
COPY data/photos ./data/photos
RUN useradd --create-home app && mkdir .cache accounts && chown -R app /app/.cache /app/data /app/accounts
USER app
# Contas de usuários: monte um volume aqui para não perdê-las.
ENV FIT_ACCOUNTS_DB=/app/accounts/accounts.db
# O acervo já vai aberto na imagem: o contêiner responde assim que liga.
RUN python -c "from fitrecipe.index import unpack; unpack('data/recipes.db')" && rm data/recipes.db.xz
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready')"]
CMD ["fitrecipe", "serve", "--host", "0.0.0.0"]
