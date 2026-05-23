# Self-Update System

## Overview

The Glasseye OS Self-Update System enables autonomous system updates without human intervention. This production-grade system manages version control, safe updates, automatic rollback, and scheduled maintenance windows to ensure continuous operation during bug bounty research activities.

## Architecture

### Components

```
glasseye_os/core/self_update.py
├── SelfUpdateManager          # Main update orchestrator
├── SemanticVersion            # Version management
├── UpdateManifest             # Update metadata
├── BackupSnapshot             # System backup handling
├── UpdateRecord               # Update history tracking
└── TimeWindow                 # Maintenance scheduling
```

### Update Workflow

```
1. Check for Updates → 2. Download Package → 3. Verify Integrity
                                                      ↓
                                              4. Create Backup
                                                      ↓
                                              5. Apply Update
                                                      ↓
                                              6. Validate System
                                                      ↓
                                    ┌─────────────────┴──────────────┐
                                    ↓                                ↓
                          7a. Success: Commit               7b. Failure: Rollback
                                    ↓                                ↓
                           8. Cleanup Backups              8. Restore Snapshot
```

## Update Channels

The system supports three update channels with different stability guarantees:

### Stable Channel (Default)
- **Purpose**: Production deployments
- **Testing**: Extensive QA and beta testing
- **Frequency**: Monthly releases
- **Risk**: Minimal
- **Use When**: Running critical bug bounty operations

### Beta Channel
- **Purpose**: Pre-production testing
- **Testing**: Community testing and validation
- **Frequency**: Weekly releases
- **Risk**: Low
- **Use When**: Testing new features in non-critical environments

### Dev Channel
- **Purpose**: Bleeding-edge development
- **Testing**: Minimal automated testing only
- **Frequency**: Daily builds
- **Risk**: High
- **Use When**: Contributing to development or testing experimental features

## Usage

### Basic Setup

```python
from glasseye_os.core.self_update import SelfUpdateManager, UpdateChannel
from pathlib import Path

# Initialize update manager
manager = SelfUpdateManager(
    base_dir=Path("/opt/glasseye_os"),
    github_repo="glasseye/glasseye-os",
    update_channel=UpdateChannel.STABLE,
    backup_retention=5,  # Keep last 5 backups
    check_interval=3600,  # Check every hour
)

# Check for updates
manifest = await manager.check_for_updates()
if manifest:
    print(f"Update available: {manifest.version}")
    print(f"Changelog: {manifest.changelog}")

# Execute update
record = await manager.execute_update(manifest)
if record.status == UpdateStatus.COMPLETED:
    print(f"Successfully updated to {record.version_to}")
else:
    print(f"Update failed: {record.error}")
```

### Scheduled Updates

```python
from glasseye_os.core.self_update import TimeWindow

# Define maintenance window (2-4 AM, weekends only)
window = TimeWindow(
    start_hour=2,
    start_minute=0,
    end_hour=4,
    end_minute=0,
    days_of_week=[5, 6],  # Saturday=5, Sunday=6
)

# Schedule update for next maintenance window
await manager.schedule_update(manifest, window)
```

### Automatic Update Loop

```python
# Run continuous auto-update check
await manager.auto_update_loop(check_interval=3600)
```

### Manual Rollback

```python
# Get update history
history = manager.get_update_history()

# Find last successful update
last_update = history[-1]

# Rollback if needed
if last_update.rollback_snapshot:
    snapshot = BackupSnapshot.from_dict(
        json.loads(
            (manager.backups_dir / last_update.rollback_snapshot / "metadata.json").read_text()
        )
    )
    await manager.rollback_update(snapshot)
```

## Integration

### With Task Orchestrator

```python
from glasseye_os.core.orchestration.tasks import TaskOrchestrator, Task, TaskPriority

orchestrator = TaskOrchestrator()

# Create update task
update_task = Task(
    name="system_update",
    func=manager.execute_update,
    args=(manifest,),
    priority=TaskPriority.CRITICAL,
    timeout=1800,  # 30 minute timeout
)

# Submit task
await orchestrator.submit(update_task)
```

### With Health Monitoring

```python
from glasseye_os.core.monitoring.health import HealthMonitor

health_monitor = HealthMonitor()

# Only update if system is healthy
if health_monitor.is_healthy():
    record = await manager.execute_update(manifest)
else:
    logger.warning("System unhealthy, deferring update")
```

### With Glasseye OS System

```python
from glasseye_os.core.system import GlasseyeOS

class GlasseyeOS:
    def __init__(self, config):
        # ... existing initialization ...
        
        # Add self-update capability
        self.update_manager = SelfUpdateManager(
            base_dir=config.base_dir,
            update_channel=config.update_channel,
        )
    
    async def start(self):
        # ... existing startup ...
        
        # Start auto-update loop in background
        asyncio.create_task(self.update_manager.auto_update_loop())
```

## Safety Features

### Pre-Update Health Check

The system verifies health before updates:

- CPU usage < 80%
- Memory usage < 80%
- Disk space > 10% free
- No critical tasks running
- Database connection healthy

### Atomic Updates

Updates are atomic - either all components update or none:

1. Download all files to temporary location
2. Verify checksums for all files
3. Create complete system backup
4. Apply all changes in transaction
5. Validate complete system
6. Commit or rollback as single operation

### Automatic Rollback

Rollback triggers automatically on:

- Download failure
- Checksum mismatch
- Backup creation failure
- Import/validation failure
- System health degradation

### Canary Deployment

Updates test non-critical components first:

1. Update plugins
2. Update agents
3. Update core modules
4. Update orchestration
5. Validate each stage before proceeding

### Emergency Stop

Manual emergency stop mechanism:

```python
# Create emergency stop file
(manager.base_dir / "STOP_UPDATE").touch()

# Update loop will detect and abort
```

## Configuration

### Environment Variables

```bash
# Update channel
GLASSEYE_UPDATE_CHANNEL=stable  # stable|beta|dev

# GitHub repository
GLASSEYE_GITHUB_REPO=glasseye/glasseye-os

# Check interval (seconds)
GLASSEYE_UPDATE_CHECK_INTERVAL=3600

# Backup retention count
GLASSEYE_BACKUP_RETENTION=5
```

### Configuration File

`updates/update_config.yaml`:

```yaml
channel: stable
backup_retention: 5
last_check: 2024-05-18T12:00:00

# Maintenance windows
maintenance_windows:
  - start_hour: 2
    start_minute: 0
    end_hour: 4
    end_minute: 0
    days_of_week: [5, 6]  # Weekend nights

# Disable auto-updates
auto_update_enabled: true

# Require manual approval for major versions
major_version_approval: false
```

## Update Manifest Format

GitHub releases should include a manifest file:

`release-manifest.json`:

```json
{
  "version": "2.0.0",
  "channel": "stable",
  "release_date": "2024-05-18T00:00:00Z",
  "changelog": "## New Features\n- Feature 1\n- Feature 2",
  "breaking_changes": [
    "Database schema migration required",
    "Configuration format changed"
  ],
  "dependencies": {
    "python": ">=3.11",
    "redis": ">=5.0.0",
    "postgresql": ">=14.0"
  },
  "components": [
    "core",
    "agents",
    "plugins"
  ],
  "download_url": "https://github.com/glasseye/glasseye-os/releases/download/v2.0.0/glasseye-os-2.0.0.tar.gz",
  "checksum": "sha256:abc123...",
  "signature": "gpg:def456...",
  "min_version": "1.5.0",
  "max_version": null
}
```

## Troubleshooting

### Update Fails to Download

**Symptom**: Download times out or fails

**Solutions**:
```bash
# Check network connectivity
curl -I https://api.github.com

# Verify GitHub API access
curl https://api.github.com/repos/glasseye/glasseye-os/releases

# Check disk space
df -h /opt/glasseye_os

# Manual download
wget https://github.com/glasseye/glasseye-os/releases/download/v2.0.0/glasseye-os-2.0.0.tar.gz
```

### Checksum Verification Fails

**Symptom**: "Checksum mismatch" error

**Solutions**:
```bash
# Verify download integrity
sha256sum glasseye-os-2.0.0.tar.gz

# Re-download
rm -f glasseye-os-2.0.0.tar.gz
# Try download again

# Skip verification (UNSAFE - only for testing)
manager.verify_update(update_path, expected_checksum=None)
```

### Update Validation Fails

**Symptom**: System fails validation after update

**Solutions**:
```bash
# Check Python imports
python3 -c "import glasseye_os; print('OK')"

# Verify module structure
ls -la glasseye_os/core/

# Check permissions
chmod -R 755 glasseye_os/

# Manual rollback
cd /opt/glasseye_os
rm -rf glasseye_os
cp -r backups/backup_YYYYMMDD_HHMMSS/core glasseye_os
```

### Rollback Fails

**Symptom**: Automatic rollback doesn't restore system

**Solutions**:
```bash
# List available backups
ls -la /opt/glasseye_os/backups/

# Manual restore
cd /opt/glasseye_os
BACKUP_ID=backup_20240518_120000
rm -rf glasseye_os
cp -r backups/$BACKUP_ID/core glasseye_os

# Restore database if needed
cp backups/$BACKUP_ID/database.db data/glasseye.db

# Restart system
systemctl restart glasseye-os
```

### System Stuck in Update

**Symptom**: Update appears hung

**Solutions**:
```bash
# Check update status
tail -f /opt/glasseye_os/logs/glasseye_os.log

# Check for lock files
ls -la /opt/glasseye_os/updates/

# Force stop update
touch /opt/glasseye_os/STOP_UPDATE

# Kill update process (last resort)
pkill -f "glasseye.*update"

# Clean up partial update
rm -rf /opt/glasseye_os/updates/download_*
```

## Best Practices

### Development

1. **Test in Dev First**: Always test updates in dev channel first
2. **Version Pinning**: Pin critical dependencies to specific versions
3. **Breaking Changes**: Document all breaking changes in manifest
4. **Migration Scripts**: Include database/config migration helpers
5. **Validation Tests**: Add validation tests for critical functionality

### Production

1. **Schedule Updates**: Use maintenance windows for production updates
2. **Monitor Health**: Check system health before and after updates
3. **Backup Verification**: Periodically test backup restoration
4. **Update History**: Review update history for patterns
5. **Gradual Rollout**: Update non-critical systems first

### Security

1. **Verify Signatures**: Always verify GPG signatures on updates
2. **Checksum Validation**: Never skip checksum verification
3. **Source Verification**: Only accept updates from official repository
4. **Audit Logs**: Review update audit logs regularly
5. **Access Control**: Restrict update configuration access

## Update History

View update history:

```python
history = manager.get_update_history()

for record in history:
    print(f"Update: {record.version_from} → {record.version_to}")
    print(f"Status: {record.status}")
    print(f"Started: {record.started_at}")
    print(f"Completed: {record.completed_at}")
    if record.error:
        print(f"Error: {record.error}")
    print()
```

## Monitoring

### Metrics

The system tracks:

- Update check frequency
- Update success/failure rate
- Download times
- Backup creation times
- Rollback frequency
- System downtime during updates

### Alerts

Configure alerts for:

- Update failures
- Rollback events
- Download timeouts
- Checksum mismatches
- Validation failures

## API Reference

See module docstrings for complete API documentation:

```python
help(SelfUpdateManager)
help(SemanticVersion)
help(UpdateManifest)
help(BackupSnapshot)
```

## Contributing

To contribute to the self-update system:

1. Add tests for new features
2. Update documentation
3. Test with all update channels
4. Verify rollback functionality
5. Test migration scenarios

## License

Same as Glasseye OS - see LICENSE file.
