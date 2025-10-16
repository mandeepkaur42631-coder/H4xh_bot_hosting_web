
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc git curl && apt-get clean && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements_web.txt /app/requirements_web.txt
RUN python3 -m pip install --upgrade pip
RUN python3 -m pip install -r requirements_web.txt
COPY . /app
RUN mkdir -p /app/uploads
EXPOSE 5000
CMD ["gunicorn", "--workers", "1", "--bind", "0.0.0.0:5000", "app:app"]
