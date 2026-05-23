# Glasseye Security Sandbox - Docker Configuration

This directory contains Docker security configurations for the Glasseye AI OS security sandbox.

## Files

### `secure-sandbox.dockerfile`
Hardened Docker image for sandbox execution. Features:
- Python 3.11 slim base
- Security tools (iptables, AppArmor, seccomp)
- Non-root user (UID 1000)
- Minimal attack surface
- Removed setuid binaries

### `docker-compose-sandbox.yml`
Docker Compose configuration with security hardening:
- Read-only root filesystem
- Capability dropping (CAP_DROP ALL)
- Seccomp and AppArmor profiles
- Resource limits (CPU, memory, PIDs)
- Network isolation
- Tmpfs mounts with restrictions

### `seccomp-profile.json`
Seccomp system call filtering profile:
- Whitelists safe syscalls (read, write, socket, etc.)
- Blocks dangerous syscalls (ptrace, mount, reboot, etc.)
- Prevents container escape attempts
- Prevents privilege escalation

### `limits.conf`
User resource limits for sandbox user:
- Process limits (100 max)
- File descriptor limits (1024 max)
- Memory limits (2GB max)
- CPU time limits
- File size limits

## Building the Image

```bash
cd /home/x/GlassseyeOS
docker build -f docker/secure-sandbox.dockerfile -t glasseye-sandbox:latest .
```

## Running with Docker Compose

```bash
cd /home/x/GlassseyeOS
SANDBOX_ID=test docker-compose -f docker/docker-compose-sandbox.yml up -d
```

## Security Features

1. **Container Isolation**
   - Read-only root filesystem
   - Private network namespace
   - Isolated IPC namespace

2. **Capability Dropping**
   - All capabilities dropped by default
   - Only NET_RAW added if needed

3. **Syscall Filtering**
   - Seccomp profile blocks dangerous syscalls
   - Prevents ptrace, mount, reboot, setns, etc.

4. **Resource Limits**
   - 1 CPU core max
   - 2GB memory max
   - 100 processes max
   - Tmpfs size limits

5. **User Security**
   - Non-root user (sandbox:1000)
   - No new privileges
   - Restrictive umask (0077)

## Testing

Run security tests:
```bash
cd /home/x/GlassseyeOS
python3 -m pytest tests/test_security_sandbox.py -v
```

## Maintenance

### Updating Seccomp Profile

Edit `seccomp-profile.json` to add/remove allowed syscalls.

### Updating AppArmor Profile

Modify Docker Compose security options to reference custom AppArmor profile.

### Updating Resource Limits

Edit `limits.conf` or Docker Compose resource limits.

## Troubleshooting

### Container won't start

Check Docker logs:
```bash
docker logs glasseye-sandbox-<id>
```

### Seccomp errors

Verify seccomp profile path in docker-compose.yml:
```bash
ls -l /home/x/GlassseyeOS/docker/seccomp-profile.json
```

### Permission denied errors

Ensure sandbox user has proper permissions:
```bash
docker exec glasseye-sandbox-<id> id
```

Should show: `uid=1000(sandbox) gid=1000(sandbox)`

## References

- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- [Seccomp Profile Specification](https://docs.docker.com/engine/security/seccomp/)
- [AppArmor Docker Integration](https://docs.docker.com/engine/security/apparmor/)
- [CIS Docker Benchmark](https://www.cisecurity.org/benchmark/docker)
