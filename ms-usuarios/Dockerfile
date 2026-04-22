FROM python:3.9-slim
RUN pip install flask requests mysql-connector-python flask-cors
WORKDIR /app
COPY app.py .
EXPOSE 5001
CMD ["python", "app.py"]
