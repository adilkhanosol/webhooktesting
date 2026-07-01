FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y libmagic1 && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# RUN django-admin startproject core .

# Copy project
COPY . .
 
RUN apt-get update && apt-get install -y curl

# Run the application
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]