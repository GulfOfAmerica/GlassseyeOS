# Glasseye OS Self-Update Quick Start

## 🚀 5-Minute Setup

### Step 1: Verify Installation
```bash
cd /home/x/GlassseyeOS
python3 -c "from glasseye_os.core.self_update import SelfUpdateManager; print('✓ Ready')"
```

### Step 2: Check Current Version
```python
from glasseye_os.core.self_update import SelfUpdateManager
from pathlib import Path

manager = SelfUpdateManager(base_dir=Path("/opt/glasseye_os"))
print(f"Current version: {manager.current_version}")
```

### Step 3: Check for Updates
```python
import asyncio
from glasseye_os.core.self_update import SelfUpdateManager
from pathlib import Path

async def check():
    manager = SelfUpdateManager(base_dir=Path("/opt/glasseye_os"))
    manifest = await manager.check_for_updates()
    
    if manifest:
        print(f"Update available: {manifest.version}")
        print(f"Channel: {manifest.channel.value}")
        print(f"Released: {manifest.release_date}")
        print(f"\nChangelog:\n{manifest.changelog}")
    else:
        print("System is up to date!")

asyncio.run(check())
```

### Step 4: Apply Update
```python
import asyncio
from glasseye_os.core.self_update import SelfUpdateManager
from pathlib import Path

async def update():
    manager = SelfUpdateManager(base_dir=Path("/opt/glasseye_os"))
    manifest = await manager.check_for_updates()
    
    if manifest:
        print(f"Applying update to {manifest.version}...")
        record = await manager.execute_update(manifest)
        
        if record.status.value == "completed":
            print(f"✅ Success! Updated to {record.version_to}")
        else:
            print(f"❌ Failed: {record.error}")

asyncio.run(update())
```

### Step 5: Enable Auto-Updates
```python
from glasseye_os.core.system import GlasseyeOS

# The GlasseyeOS system now includes auto-update by default!
os = GlasseyeOS()
await os.start()  # Auto-update loop starts automatically
```

## 📋 Common Tasks

### View Update History
```python
manager = SelfUpdateManager(base_dir=Path("/opt/glasseye_os"))
history = manager.get_update_history()

for record in history:
    print(f"{record.version_from} → {record.version_to}: {record.status.value}")
```

### Schedule Updates for Maintenance Window
```python
from glasseye_os.core.self_update import TimeWindow

# Weekend nights, 2-4 AM
window = TimeWindow(
    start_hour=2, start_minute=0,
    end_hour=4, end_minute=0,
    days_of_week=[5, 6]  # Sat, Sun
)

await manager.schedule_update(manifest, window)
```

### Switch Update Channel
```python
from glasseye_os.core.self_update import UpdateChannel

manager.update_channel = UpdateChannel.BETA  # or STABLE, DEV
manager._save_config()
print(f"Switched to {manager.update_channel.value} channel")
```

### Create Manual Backup
```python
snapshot = await manager.backup_system()
print(f"Backup created: {snapshot.snapshot_id}")
print(f"Location: {snapshot.backup_path}")
```

### Rollback to Previous Version
```python
# Get last update
history = manager.get_update_history()
last_update = history[-1]

# Load snapshot
import json
from glasseye_os.core.self_update import BackupSnapshot
snapshot_path = manager.backups_dir / last_update.rollback_snapshot / "metadata.json"
snapshot_data = json.load(open(snapshot_path))

# Rollback
await manager.rollback_update(snapshot)
```

## ⚙️ Configuration

### Environment Variables
```bash
export GLASSEYE_UPDATE_CHANNEL=stable
export GLASSEYE_BACKUP_RETENTION=5
export GLASSEYE_UPDATE_CHECK_INTERVAL=3600
```

### Config File: `updates/update_config.yaml`
```yaml
channel: stable
backup_retention: 5
auto_update_enabled: true
```

## 🔍 Monitoring

### Check Update Status
```python
if manager.update_in_progress:
    print("⚠️  Update in progress")
else:
    print("✅ System idle")
```

### View Backups
```python
backups = list(manager.backups_dir.iterdir())
print(f"Total backups: {len(backups)}")
for backup in backups[-5:]:  # Last 5
    print(f"  - {backup.name}")
```

## 🚨 Troubleshooting

### Update Fails
```python
# Check logs
tail -f /opt/glasseye_os/logs/glasseye_os.log

# View last update error
history = manager.get_update_history()
if history and history[-1].error:
    print(f"Error: {history[-1].error}")
```

### Manual Cleanup
```bash
# Clean up old downloads
rm -rf /opt/glasseye_os/updates/download_*

# Clean up old backups
cd /opt/glasseye_os
python3 -c "
import asyncio
from glasseye_os.core.self_update import SelfUpdateManager
from pathlib import Path

async def cleanup():
    manager = SelfUpdateManager(base_dir=Path('/opt/glasseye_os'))
    await manager.cleanup_old_backups()
    print('✓ Cleanup complete')

asyncio.run(cleanup())
"
```

## 📚 Learn More

- **Full Documentation**: `/docs/self-update.md`
- **Examples**: `/examples/self_update_examples.py`
- **Tests**: `/tests/unit/test_self_update.py`
- **Implementation Summary**: `/SELF_UPDATE_COMPLETE.md`

## 🎯 Production Checklist

- [ ] Configure update channel (default: stable)
- [ ] Set maintenance window
- [ ] Enable auto-update loop
- [ ] Monitor first few updates
- [ ] Test rollback procedure
- [ ] Configure backup retention
- [ ] Set up update notifications
- [ ] Review update history regularly

---

**Ready to go autonomous! 🚀**
