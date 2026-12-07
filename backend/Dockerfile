
# 1. Use Python 3.12 as the base image
FROM python:3.12-slim

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy requirements.txt into the container
COPY requirements.txt .

# 4. Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the application code
COPY main/ ./main/

# 6. Start the FastAPI application
CMD ["uvicorn", "main.main:app", "--host", "0.0.0.0", "--port", "8000"]
