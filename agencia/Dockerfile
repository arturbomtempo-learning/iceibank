FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

ENV DATA_DIR=/dados
ENV HOST=0.0.0.0
ENV PYTHONUNBUFFERED=1

VOLUME /dados

CMD ["python", "src/app.py"]
