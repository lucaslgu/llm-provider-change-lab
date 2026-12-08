FROM grafana/k6:1.2.3 AS loadtool
FROM python:3.12-slim
WORKDIR /app
COPY --from=loadtool /usr/bin/k6 /usr/local/bin/k6
COPY requirements.txt .
RUN pip install --disable-pip-version-check --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "lab.demo"]
