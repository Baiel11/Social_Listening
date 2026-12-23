FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
RUN useradd -m app
USER app
ENTRYPOINT ["python", "-m", "src.main"]
CMD ["--platform", "youtube"]
