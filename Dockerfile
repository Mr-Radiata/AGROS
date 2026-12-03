FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV HOST=0.0.0.0 PORT=8766 AGROSALT_DATA=/data
EXPOSE 8766
CMD ["python","app.py"]
