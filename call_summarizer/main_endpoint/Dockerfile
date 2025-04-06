# Use Python 3.11 as the base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy project files
COPY endpoint.py ./
COPY requirements.txt ./

# Install dependencies
RUN pip install -r requirements.txt


# Expose port 8000
EXPOSE 8000

# Command to run the FastAPI app
CMD ["uvicorn", "endpoint:app", "--host", "0.0.0.0", "--port", "8000"]
