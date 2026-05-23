#!/usr/bin/env python3
"""
Example: Using the Glasseye OS Self-Update System

This script demonstrates various ways to use the autonomous self-update system.
"""

import asyncio
from pathlib import Path
from glasseye_os.core.self_update import (
    SelfUpdateManager,
    UpdateChannel,
    TimeWindow,
    SemanticVersion,
)


async def example_basic_update():
    """Example 1: Basic update check and execution"""
    print("\n=== Example 1: Basic Update ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
        github_repo="glasseye/glasseye-os",
        update_channel=UpdateChannel.STABLE,
    )
    
    print(f"Current version: {manager.current_version}")
    
    manifest = await manager.check_for_updates()
    
    if manifest:
        print(f"Update available: {manifest.version}")
        print(f"Changelog:\n{manifest.changelog}")
        
        user_confirm = input("Apply update? (y/n): ")
        if user_confirm.lower() == 'y':
            record = await manager.execute_update(manifest)
            
            if record.status.value == "completed":
                print(f"✓ Successfully updated to {record.version_to}")
            else:
                print(f"✗ Update failed: {record.error}")
    else:
        print("No updates available")


async def example_scheduled_update():
    """Example 2: Scheduled update during maintenance window"""
    print("\n=== Example 2: Scheduled Update ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
        update_channel=UpdateChannel.STABLE,
    )
    
    window = TimeWindow(
        start_hour=2,
        start_minute=0,
        end_hour=4,
        end_minute=0,
        days_of_week=[5, 6],  # Saturday and Sunday
    )
    
    print(f"Maintenance window: {window.start_hour:02d}:{window.start_minute:02d} - {window.end_hour:02d}:{window.end_minute:02d}")
    print(f"Days: {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][window.days_of_week[0]]}, {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][window.days_of_week[1]]}")
    
    manifest = await manager.check_for_updates()
    if manifest:
        print(f"Update {manifest.version} will be applied during next maintenance window")
        # await manager.schedule_update(manifest, window)


async def example_auto_update_loop():
    """Example 3: Automatic update loop"""
    print("\n=== Example 3: Auto-Update Loop ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
        update_channel=UpdateChannel.BETA,
        check_interval=3600,  # Check every hour
    )
    
    print("Starting auto-update loop (press Ctrl+C to stop)...")
    print("This will check for updates every hour and apply them automatically")
    
    # In production, this would run indefinitely
    # await manager.auto_update_loop()
    
    print("Auto-update loop would run here (disabled for example)")


async def example_update_history():
    """Example 4: View update history"""
    print("\n=== Example 4: Update History ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
    )
    
    history = manager.get_update_history()
    
    if history:
        print(f"Found {len(history)} update records:\n")
        for record in history[-5:]:  # Show last 5
            print(f"Update: {record.version_from} → {record.version_to}")
            print(f"Status: {record.status.value}")
            print(f"Started: {record.started_at}")
            if record.completed_at:
                duration = record.completed_at - record.started_at
                print(f"Duration: {duration.total_seconds():.1f}s")
            if record.error:
                print(f"Error: {record.error}")
            print()
    else:
        print("No update history found")


async def example_manual_rollback():
    """Example 5: Manual rollback to previous version"""
    print("\n=== Example 5: Manual Rollback ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
    )
    
    history = manager.get_update_history()
    
    if history:
        last_update = history[-1]
        print(f"Last update: {last_update.version_from} → {last_update.version_to}")
        print(f"Status: {last_update.status.value}")
        
        if last_update.rollback_snapshot:
            print(f"Snapshot available: {last_update.rollback_snapshot}")
            
            user_confirm = input("Rollback to previous version? (y/n): ")
            if user_confirm.lower() == 'y':
                import json
                snapshot_path = manager.backups_dir / last_update.rollback_snapshot / "metadata.json"
                with open(snapshot_path) as f:
                    from glasseye_os.core.self_update import BackupSnapshot
                    snapshot_data = json.load(f)
                    snapshot = BackupSnapshot(
                        snapshot_id=snapshot_data["snapshot_id"],
                        timestamp=snapshot_data["timestamp"],
                        version=SemanticVersion.parse(snapshot_data["version"]),
                        backup_path=Path(snapshot_data["backup_path"]),
                    )
                
                success = await manager.rollback_update(snapshot)
                if success:
                    print("✓ Rollback successful")
                else:
                    print("✗ Rollback failed")
        else:
            print("No rollback snapshot available")
    else:
        print("No update history found")


async def example_channel_switching():
    """Example 6: Switch update channels"""
    print("\n=== Example 6: Update Channel Management ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
    )
    
    print(f"Current channel: {manager.update_channel.value}")
    print("\nAvailable channels:")
    print("  - stable: Production releases (recommended)")
    print("  - beta: Pre-release testing")
    print("  - dev: Bleeding edge (unstable)")
    
    # Switch to beta for testing
    manager.update_channel = UpdateChannel.BETA
    manager._save_config()
    print(f"\nSwitched to channel: {manager.update_channel.value}")


async def example_backup_management():
    """Example 7: Backup management"""
    print("\n=== Example 7: Backup Management ===")
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
        backup_retention=5,
    )
    
    # Create manual backup
    print("Creating system backup...")
    snapshot = await manager.backup_system()
    print(f"✓ Backup created: {snapshot.snapshot_id}")
    print(f"  Location: {snapshot.backup_path}")
    print(f"  Version: {snapshot.version}")
    print(f"  Components: {', '.join(snapshot.components)}")
    
    # List existing backups
    backups = list(manager.backups_dir.iterdir())
    print(f"\nTotal backups: {len(backups)}")
    print(f"Retention limit: {manager.backup_retention}")
    
    # Cleanup old backups
    if len(backups) > manager.backup_retention:
        print("\nCleaning up old backups...")
        await manager.cleanup_old_backups()
        remaining = list(manager.backups_dir.iterdir())
        print(f"✓ Removed {len(backups) - len(remaining)} old backups")


async def example_health_aware_update():
    """Example 8: Update with health check integration"""
    print("\n=== Example 8: Health-Aware Update ===")
    
    from glasseye_os.core.monitoring.health import HealthMonitor
    
    manager = SelfUpdateManager(
        base_dir=Path("/opt/glasseye_os"),
    )
    
    health_monitor = HealthMonitor()
    
    manifest = await manager.check_for_updates()
    if manifest:
        # Only update if system is healthy
        if health_monitor.is_healthy():
            print("✓ System healthy, proceeding with update")
            # record = await manager.execute_update(manifest)
        else:
            print("⚠ System unhealthy, deferring update")
            health_status = health_monitor.get_health_status()
            print(f"  CPU: {health_status['cpu_percent']:.1f}%")
            print(f"  Memory: {health_status['memory_percent']:.1f}%")
    else:
        print("No updates available")


async def main():
    """Run all examples"""
    print("=" * 60)
    print("Glasseye OS Self-Update System Examples")
    print("=" * 60)
    
    try:
        # Comment out examples you don't want to run
        await example_basic_update()
        await example_scheduled_update()
        await example_auto_update_loop()
        await example_update_history()
        await example_manual_rollback()
        await example_channel_switching()
        await example_backup_management()
        await example_health_aware_update()
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print("Examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
