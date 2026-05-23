# Secure Sandbox Dockerfile for Glasseye AI OS
# Hardened container for executing potentially dangerous agent operations

FROM python:3.11-slim

# Metadata
LABEL maintainer="Glasseye Security Team"
LABEL version="1.0"
LABEL description="Hardened security sandbox for Glasseye AI OS"

# Security hardening - install necessary tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    iptables \
    apparmor \
    libseccomp2 \
    curl \
    ca-certificates \
    gnupg \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Install Python security packages
RUN pip install --no-cache-dir \
    psutil \
    docker \
    pyyaml \
    cryptography

# Create non-root sandbox user with minimal privileges
RUN useradd -m -u 1000 -s /bin/bash sandbox && \
    mkdir -p /workspace && \
    chown -R sandbox:sandbox /workspace

# Create required directories with proper permissions
RUN mkdir -p /var/log/sandbox && \
    chown sandbox:sandbox /var/log/sandbox

# Set restrictive umask
RUN echo "umask 0077" >> /home/sandbox/.bashrc

# Remove unnecessary setuid binaries to prevent privilege escalation
RUN find / -xdev -type f -perm -4000 -exec chmod u-s {} \; 2>/dev/null || true

# Configure system limits
COPY --chown=sandbox:sandbox limits.conf /etc/security/limits.d/sandbox.conf

# Workspace directory for execution
WORKDIR /workspace

# Switch to non-root user
USER sandbox

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD pgrep -u sandbox > /dev/null || exit 1

# Default command (can be overridden)
CMD ["/bin/bash"]
