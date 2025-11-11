# Dockerfile - ONLY static analysis tools
FROM ubuntu:22.04

ENV http_proxy "http://proxy-iil.intel.com:912"
ENV https_proxy "http://proxy-iil.intel.com:912"
ENV no_proxy "localhost,intel.com,127.0.0.0/8,172.16.0.0/20,192.168.0.0/16,10.0.0.0/8"

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    cppcheck \
    flawfinder \
    clang \
    clang-tidy \
    clang-tools \
    python3 \
    grep \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy custom pattern scanner
COPY tools/custom_pattern_scanner.py /usr/local/bin/custom_pattern_scanner.py
RUN chmod +x /usr/local/bin/custom_pattern_scanner.py

# Create non-root user
RUN useradd -r -s /bin/false analyzer

USER analyzer
WORKDIR /src

# Default to bash shell so any tool can be run
# Usage: docker run static-analyzer cppcheck <args>
#        docker run static-analyzer flawfinder <args>
#        docker run static-analyzer clang-tidy <args>
#        docker run static-analyzer custom_pattern_scanner.py <args>
#        docker run static-analyzer clang <args>
CMD ["/bin/bash"]