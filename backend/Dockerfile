FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY tests tests
ENV BIND_HOST=0.0.0.0
USER 1000
EXPOSE 8000
CMD ["python","run.py"]
