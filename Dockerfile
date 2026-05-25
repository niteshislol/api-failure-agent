# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Install Node.js (for the mock server)
RUN apt-get update && \
    apt-get install -y curl && \
    curl -fsSL https://deb.nodesource.com/setup_18.x | bash - && \
    apt-get install -y nodejs && \
    rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app

# Copy the whole project
COPY . /app

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Make the start script executable
RUN chmod +x start.sh

# The PORT environment variable will be provided by Render (defaults to 8000)
ENV PORT 8000

# Run the unified start script
CMD ["./start.sh"]
