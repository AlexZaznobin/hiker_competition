FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies, including git and build tools
RUN apt-get update && apt-get install -y \
    git \
    wget \
    build-essential \
    python3-pip \
    libavformat-dev \
    libavcodec-dev \
    libavdevice-dev \
    libavutil-dev \
    libswresample-dev \
    libswscale-dev \
    libpostproc-dev \
    libavfilter-dev && \
    apt-get clean

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir ffprobe pydub

# Clone FFmpeg from the official repository and build it
RUN git clone https://git.ffmpeg.org/ffmpeg.git ffmpeg && \
    cd ffmpeg && \
    ./configure --disable-x86asm && \
    make && \
    make install && \
    cd .. && \
    rm -rf ffmpeg

# Copy application files
COPY . /app

# Command to run FastAPI app
CMD ["uvicorn", "text_extractor:app", "--host", "0.0.0.0", "--port", "8000"]
