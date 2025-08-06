# Use a lightweight Python base image
FROM python:3.10

# Set the working directory inside the container
WORKDIR /app

# Set proxy environment variables (if applicable)
# ENV http_proxy=http://proxy-dmz.intel.com:912
# ENV https_proxy=http://proxy-dmz.intel.com:912

RUN apt-get update -o Acquire::http::Proxy="http://proxy-dmz.intel.com:912" \
    && apt-get install -y \
    libgirepository1.0-dev \
    build-essential \
    pkg-config \
    libcairo2-dev \
    gir1.2-gtk-3.0

# Copy the current directory contents into the container's /app directory
COPY . /app

# Upgrade pip to the latest version
RUN pip install --upgrade pip --proxy http://proxy-dmz.intel.com:912

RUN pip install --no-cache-dir --proxy http://proxy-dmz.intel.com:912 -r requirements.txt

CMD ["/bin/bash"]
