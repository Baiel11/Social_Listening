FROM python:3.12-slim
WORKDIR /app
RUN useradd -m app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app:app src ./src
USER app
ENTRYPOINT ["python", "-m", "src.main"]
CMD ["--platform", "youtube"]