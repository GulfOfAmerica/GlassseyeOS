"""Autonomous Self-Update System for Glasseye AI OS

This module enables the Glasseye OS to update itself autonomously without human intervention.
Features include:
- Git-based version management with semantic versioning
- Safe update discovery and verification
- Atomic updates with automatic rollback on failure
- Component-specific update handlers
- Scheduled update windows to avoid disrupting bug bounty operations
"""

import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import aiohttp
import yaml

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


class UpdateChannel(str, Enum):
    """Update channel selection"""
    STABLE = "stable"
    BETA = "beta"
    DEV = "dev"


class UpdateStatus(str, Enum):
    """Update execution status"""
    CHECKING = "checking"
    AVAILABLE = "available"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    BACKING_UP = "backing_up"
    APPLYING = "applying"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class ComponentType(str, Enum):
    """Type of component being updated"""
    CORE_OS = "core_os"
    AGENT = "agent"
    PLUGIN = "plugin"
    DEPENDENCY = "dependency"
    CONFIG = "config"
    DATABASE = "database"


@dataclass
class SemanticVersion:
    """Semantic versioning support"""
    major: int
    minor: int
    patch: int
    prerelease: Optional[str] = None
    build: Optional[str] = None
    
    def __str__(self) -> str:
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            version += f"-{self.prerelease}"
        if self.build:
            version += f"+{self.build}"
        return version
    
    def __lt__(self, other: "SemanticVersion") -> bool:
        """Compare versions"""
        if self.major != other.major:
            return self.major < other.major
        if self.minor != other.minor:
            return self.minor < other.minor
        if self.patch != other.patch:
            return self.patch < other.patch
        
        if self.prerelease and not other.prerelease:
            return True
        if not self.prerelease and other.prerelease:
            return False
        if self.prerelease and other.prerelease:
            return self.prerelease < other.prerelease
        
        return False
    
    @classmethod
    def parse(cls, version_str: str) -> "SemanticVersion":
        """Parse version string"""
        parts = version_str.split("+")
        build = parts[1] if len(parts) > 1 else None
        
        parts = parts[0].split("-")
        prerelease = parts[1] if len(parts) > 1 else None
        
        version_parts = parts[0].split(".")
        return cls(
            major=int(version_parts[0]),
            minor=int(version_parts[1]),
            patch=int(version_parts[2]),
            prerelease=prerelease,
            build=build,
        )


@dataclass
class UpdateManifest:
    """Update manifest containing version and change information"""
    version: SemanticVersion
    channel: UpdateChannel
    release_date: datetime
    changelog: str
    breaking_changes: List[str] = field(default_factory=list)
    dependencies: Dict[str, str] = field(default_factory=dict)
    components: List[str] = field(default_factory=list)
    download_url: str = ""
    checksum: str = ""
    signature: str = ""
    min_version: Optional[SemanticVersion] = None
    max_version: Optional[SemanticVersion] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "version": str(self.version),
            "channel": self.channel.value,
            "release_date": self.release_date.isoformat(),
            "changelog": self.changelog,
            "breaking_changes": self.breaking_changes,
            "dependencies": self.dependencies,
            "components": self.components,
            "download_url": self.download_url,
            "checksum": self.checksum,
            "signature": self.signature,
            "min_version": str(self.min_version) if self.min_version else None,
            "max_version": str(self.max_version) if self.max_version else None,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UpdateManifest":
        """Create from dictionary"""
        return cls(
            version=SemanticVersion.parse(data["version"]),
            channel=UpdateChannel(data["channel"]),
            release_date=datetime.fromisoformat(data["release_date"]),
            changelog=data.get("changelog", ""),
            breaking_changes=data.get("breaking_changes", []),
            dependencies=data.get("dependencies", {}),
            components=data.get("components", []),
            download_url=data.get("download_url", ""),
            checksum=data.get("checksum", ""),
            signature=data.get("signature", ""),
            min_version=SemanticVersion.parse(data["min_version"]) if data.get("min_version") else None,
            max_version=SemanticVersion.parse(data["max_version"]) if data.get("max_version") else None,
        )


@dataclass
class BackupSnapshot:
    """System backup snapshot for rollback"""
    snapshot_id: str
    timestamp: datetime
    version: SemanticVersion
    backup_path: Path
    components: List[str] = field(default_factory=list)
    database_backup: Optional[Path] = None
    config_backup: Optional[Path] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "snapshot_id": self.snapshot_id,
            "timestamp": self.timestamp.isoformat(),
            "version": str(self.version),
            "backup_path": str(self.backup_path),
            "components": self.components,
            "database_backup": str(self.database_backup) if self.database_backup else None,
            "config_backup": str(self.config_backup) if self.config_backup else None,
            "metadata": self.metadata,
        }


@dataclass
class UpdateRecord:
    """Record of update execution"""
    update_id: str
    version_from: SemanticVersion
    version_to: SemanticVersion
    status: UpdateStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    rollback_snapshot: Optional[str] = None
    components_updated: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "update_id": self.update_id,
            "version_from": str(self.version_from),
            "version_to": str(self.version_to),
            "status": self.status.value,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "rollback_snapshot": self.rollback_snapshot,
            "components_updated": self.components_updated,
        }


@dataclass
class TimeWindow:
    """Time window for scheduled updates"""
    start_hour: int
    start_minute: int
    end_hour: int
    end_minute: int
    days_of_week: List[int] = field(default_factory=lambda: list(range(7)))
    
    def is_within_window(self, dt: Optional[datetime] = None) -> bool:
        """Check if datetime is within window"""
        dt = dt or datetime.now()
        
        if dt.weekday() not in self.days_of_week:
            return False
        
        start_minutes = self.start_hour * 60 + self.start_minute
        end_minutes = self.end_hour * 60 + self.end_minute
        current_minutes = dt.hour * 60 + dt.minute
        
        if start_minutes <= end_minutes:
            return start_minutes <= current_minutes <= end_minutes
        else:
            return current_minutes >= start_minutes or current_minutes <= end_minutes


class SelfUpdateManager:
    """Autonomous self-update manager for Glasseye OS"""
    
    def __init__(
        self,
        base_dir: Path,
        github_repo: str = "glasseye/glasseye-os",
        update_channel: UpdateChannel = UpdateChannel.STABLE,
        backup_retention: int = 5,
        check_interval: int = 3600,
    ):
        self.base_dir = Path(base_dir)
        self.github_repo = github_repo
        self.update_channel = update_channel
        self.backup_retention = backup_retention
        self.check_interval = check_interval
        
        self.updates_dir = self.base_dir / "updates"
        self.backups_dir = self.base_dir / "backups"
        self.history_file = self.updates_dir / "update_history.json"
        self.config_file = self.updates_dir / "update_config.yaml"
        
        self.updates_dir.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        
        self.current_version = self._get_current_version()
        self.update_in_progress = False
        self._load_config()
    
    def _get_current_version(self) -> SemanticVersion:
        """Get current system version from pyproject.toml"""
        pyproject_path = self.base_dir / "pyproject.toml"
        if not pyproject_path.exists():
            return SemanticVersion(0, 1, 0)
        
        try:
            with open(pyproject_path) as f:
                for line in f:
                    if line.startswith("version"):
                        version_str = line.split("=")[1].strip().strip('"')
                        return SemanticVersion.parse(version_str)
        except Exception as e:
            logger.error(f"Failed to read version: {e}")
        
        return SemanticVersion(0, 1, 0)
    
    def _load_config(self):
        """Load update configuration"""
        if self.config_file.exists():
            try:
                with open(self.config_file) as f:
                    config = yaml.safe_load(f)
                    self.update_channel = UpdateChannel(config.get("channel", "stable"))
                    self.backup_retention = config.get("backup_retention", 5)
                    logger.info(f"Loaded update config: channel={self.update_channel}")
            except Exception as e:
                logger.error(f"Failed to load update config: {e}")
    
    def _save_config(self):
        """Save update configuration"""
        config = {
            "channel": self.update_channel.value,
            "backup_retention": self.backup_retention,
            "last_check": datetime.now().isoformat(),
        }
        try:
            with open(self.config_file, "w") as f:
                yaml.dump(config, f)
        except Exception as e:
            logger.error(f"Failed to save update config: {e}")
    
    async def check_for_updates(self) -> Optional[UpdateManifest]:
        """Check for available updates from GitHub"""
        logger.info(f"Checking for updates (channel: {self.update_channel})")
        
        try:
            api_url = f"https://api.github.com/repos/{self.github_repo}/releases"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(api_url) as response:
                    if response.status != 200:
                        logger.error(f"Failed to fetch releases: {response.status}")
                        return None
                    
                    releases = await response.json()
            
            for release in releases:
                if release.get("draft"):
                    continue
                
                is_prerelease = release.get("prerelease", False)
                if self.update_channel == UpdateChannel.STABLE and is_prerelease:
                    continue
                
                version_str = release["tag_name"].lstrip("v")
                version = SemanticVersion.parse(version_str)
                
                if version > self.current_version:
                    manifest = await self._parse_release_manifest(release)
                    logger.info(f"Found update: {version} (current: {self.current_version})")
                    return manifest
            
            logger.info("No updates available")
            return None
            
        except Exception as e:
            logger.error(f"Failed to check for updates: {e}")
            return None
    
    async def _parse_release_manifest(self, release: Dict[str, Any]) -> UpdateManifest:
        """Parse GitHub release into update manifest"""
        version_str = release["tag_name"].lstrip("v")
        version = SemanticVersion.parse(version_str)
        
        channel = UpdateChannel.DEV if "dev" in version_str else \
                  UpdateChannel.BETA if release.get("prerelease") else \
                  UpdateChannel.STABLE
        
        download_url = ""
        checksum = ""
        for asset in release.get("assets", []):
            if asset["name"].endswith(".tar.gz"):
                download_url = asset["browser_download_url"]
            elif asset["name"].endswith(".sha256"):
                checksum = asset["browser_download_url"]
        
        if not download_url and release.get("tarball_url"):
            download_url = release["tarball_url"]
        
        return UpdateManifest(
            version=version,
            channel=channel,
            release_date=datetime.fromisoformat(release["published_at"].replace("Z", "+00:00")),
            changelog=release.get("body", ""),
            download_url=download_url,
            checksum=checksum,
        )
    
    async def download_update(self, manifest: UpdateManifest) -> Path:
        """Download update package"""
        logger.info(f"Downloading update {manifest.version}")
        
        download_dir = self.updates_dir / f"download_{manifest.version}"
        download_dir.mkdir(parents=True, exist_ok=True)
        
        package_path = download_dir / f"glasseye-os-{manifest.version}.tar.gz"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(manifest.download_url) as response:
                    if response.status != 200:
                        raise Exception(f"Download failed: {response.status}")
                    
                    with open(package_path, "wb") as f:
                        async for chunk in response.content.iter_chunked(8192):
                            f.write(chunk)
            
            logger.info(f"Downloaded to {package_path}")
            return package_path
            
        except Exception as e:
            logger.error(f"Failed to download update: {e}")
            raise
    
    def verify_update(self, update_path: Path, expected_checksum: Optional[str] = None) -> bool:
        """Verify update package integrity"""
        logger.info(f"Verifying update package: {update_path}")
        
        if not update_path.exists():
            logger.error("Update package not found")
            return False
        
        try:
            sha256 = hashlib.sha256()
            with open(update_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    sha256.update(chunk)
            
            checksum = sha256.hexdigest()
            logger.info(f"Package checksum: {checksum}")
            
            if expected_checksum:
                if checksum != expected_checksum:
                    logger.error("Checksum mismatch!")
                    return False
            
            if tarfile.is_tarfile(update_path):
                with tarfile.open(update_path, "r:gz") as tar:
                    tar.extractall(update_path.parent / "extract")
                logger.info("Package verified successfully")
                return True
            else:
                logger.error("Invalid tarball format")
                return False
                
        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return False
    
    async def backup_system(self) -> BackupSnapshot:
        """Create system backup before update"""
        snapshot_id = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_path = self.backups_dir / snapshot_id
        backup_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Creating backup: {snapshot_id}")
        
        try:
            core_backup = backup_path / "core"
            shutil.copytree(
                self.base_dir / "glasseye_os",
                core_backup,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"),
            )
            
            config_backup = backup_path / "config"
            config_backup.mkdir(exist_ok=True)
            if (self.base_dir / "config").exists():
                shutil.copytree(self.base_dir / "config", config_backup / "config")
            
            db_backup = None
            if (self.base_dir / "data" / "glasseye.db").exists():
                db_backup = backup_path / "database.db"
                shutil.copy2(self.base_dir / "data" / "glasseye.db", db_backup)
            
            snapshot = BackupSnapshot(
                snapshot_id=snapshot_id,
                timestamp=datetime.now(),
                version=self.current_version,
                backup_path=backup_path,
                components=["core", "config"],
                database_backup=db_backup,
                config_backup=config_backup,
            )
            
            metadata_path = backup_path / "metadata.json"
            with open(metadata_path, "w") as f:
                json.dump(snapshot.to_dict(), f, indent=2)
            
            logger.info(f"Backup created: {backup_path}")
            return snapshot
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            raise
    
    async def apply_update(self, update_path: Path, snapshot: BackupSnapshot) -> bool:
        """Apply update with atomic transaction"""
        logger.info(f"Applying update from {update_path}")
        
        extract_dir = update_path.parent / "extract"
        
        try:
            core_source = None
            for item in extract_dir.iterdir():
                if item.is_dir() and (item / "glasseye_os").exists():
                    core_source = item / "glasseye_os"
                    break
            
            if not core_source:
                logger.error("Invalid update structure")
                return False
            
            temp_backup = self.base_dir / "glasseye_os.backup"
            if temp_backup.exists():
                shutil.rmtree(temp_backup)
            
            shutil.move(self.base_dir / "glasseye_os", temp_backup)
            
            try:
                shutil.copytree(core_source, self.base_dir / "glasseye_os")
                
                if await self._validate_update():
                    shutil.rmtree(temp_backup)
                    logger.info("Update applied successfully")
                    return True
                else:
                    logger.error("Update validation failed, rolling back")
                    shutil.rmtree(self.base_dir / "glasseye_os")
                    shutil.move(temp_backup, self.base_dir / "glasseye_os")
                    return False
                    
            except Exception as e:
                logger.error(f"Update application failed: {e}")
                if temp_backup.exists():
                    shutil.rmtree(self.base_dir / "glasseye_os")
                    shutil.move(temp_backup, self.base_dir / "glasseye_os")
                raise
                
        except Exception as e:
            logger.error(f"Failed to apply update: {e}")
            return False
    
    async def _validate_update(self) -> bool:
        """Validate updated system"""
        logger.info("Validating updated system")
        
        try:
            required_modules = [
                "glasseye_os/core/system.py",
                "glasseye_os/core/config.py",
                "glasseye_os/core/orchestration/tasks.py",
            ]
            
            for module in required_modules:
                if not (self.base_dir / module).exists():
                    logger.error(f"Missing required module: {module}")
                    return False
            
            try:
                result = subprocess.run(
                    ["python3", "-c", "import glasseye_os; print('OK')"],
                    cwd=self.base_dir,
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if result.returncode != 0 or "OK" not in result.stdout:
                    logger.error(f"Import validation failed: {result.stderr}")
                    return False
            except Exception as e:
                logger.error(f"Import test failed: {e}")
                return False
            
            logger.info("Update validation successful")
            return True
            
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return False
    
    async def rollback_update(self, snapshot: BackupSnapshot) -> bool:
        """Rollback to previous snapshot"""
        logger.info(f"Rolling back to snapshot: {snapshot.snapshot_id}")
        
        try:
            if (self.base_dir / "glasseye_os").exists():
                shutil.rmtree(self.base_dir / "glasseye_os")
            
            shutil.copytree(snapshot.backup_path / "core", self.base_dir / "glasseye_os")
            
            if snapshot.config_backup:
                if (self.base_dir / "config").exists():
                    shutil.rmtree(self.base_dir / "config")
                shutil.copytree(snapshot.config_backup / "config", self.base_dir / "config")
            
            if snapshot.database_backup:
                shutil.copy2(snapshot.database_backup, self.base_dir / "data" / "glasseye.db")
            
            logger.info("Rollback completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False
    
    async def schedule_update(self, manifest: UpdateManifest, window: TimeWindow) -> None:
        """Schedule update for maintenance window"""
        logger.info(f"Scheduling update {manifest.version} for maintenance window")
        
        while not window.is_within_window():
            await asyncio.sleep(60)
        
        logger.info("Entering maintenance window, starting update")
        await self.execute_update(manifest)
    
    async def execute_update(self, manifest: UpdateManifest) -> UpdateRecord:
        """Execute complete update workflow"""
        update_id = f"update_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        record = UpdateRecord(
            update_id=update_id,
            version_from=self.current_version,
            version_to=manifest.version,
            status=UpdateStatus.CHECKING,
            started_at=datetime.now(),
        )
        
        try:
            self.update_in_progress = True
            
            record.status = UpdateStatus.DOWNLOADING
            update_path = await self.download_update(manifest)
            
            record.status = UpdateStatus.VERIFYING
            if not self.verify_update(update_path, manifest.checksum):
                raise Exception("Update verification failed")
            
            record.status = UpdateStatus.BACKING_UP
            snapshot = await self.backup_system()
            record.rollback_snapshot = snapshot.snapshot_id
            
            record.status = UpdateStatus.APPLYING
            if not await self.apply_update(update_path, snapshot):
                raise Exception("Update application failed")
            
            record.status = UpdateStatus.VALIDATING
            if not await self._validate_update():
                record.status = UpdateStatus.FAILED
                await self.rollback_update(snapshot)
                record.status = UpdateStatus.ROLLED_BACK
                raise Exception("Update validation failed")
            
            record.status = UpdateStatus.COMPLETED
            record.completed_at = datetime.now()
            self.current_version = manifest.version
            
            logger.info(f"Update completed: {self.current_version}")
            
        except Exception as e:
            # Don't overwrite ROLLED_BACK status if rollback already completed
            if record.status != UpdateStatus.ROLLED_BACK:
                record.status = UpdateStatus.FAILED
            record.error = str(e)
            record.completed_at = datetime.now()
            logger.error(f"Update failed: {e}")
            
        finally:
            self.update_in_progress = False
            await self._save_update_record(record)
        
        return record
    
    async def _save_update_record(self, record: UpdateRecord):
        """Save update record to history"""
        history = []
        if self.history_file.exists():
            with open(self.history_file) as f:
                history = json.load(f)
        
        history.append(record.to_dict())
        
        with open(self.history_file, "w") as f:
            json.dump(history, f, indent=2)
    
    def get_update_history(self) -> List[UpdateRecord]:
        """Get update history"""
        if not self.history_file.exists():
            return []
        
        try:
            with open(self.history_file) as f:
                history_data = json.load(f)
            
            history = []
            for record_data in history_data:
                history.append(UpdateRecord(
                    update_id=record_data["update_id"],
                    version_from=SemanticVersion.parse(record_data["version_from"]),
                    version_to=SemanticVersion.parse(record_data["version_to"]),
                    status=UpdateStatus(record_data["status"]),
                    started_at=datetime.fromisoformat(record_data["started_at"]),
                    completed_at=datetime.fromisoformat(record_data["completed_at"]) if record_data.get("completed_at") else None,
                    error=record_data.get("error"),
                    rollback_snapshot=record_data.get("rollback_snapshot"),
                    components_updated=record_data.get("components_updated", []),
                ))
            
            return history
            
        except Exception as e:
            logger.error(f"Failed to load update history: {e}")
            return []
    
    async def cleanup_old_backups(self):
        """Clean up old backup snapshots"""
        backups = sorted(self.backups_dir.iterdir(), key=lambda p: p.stat().st_mtime)
        
        while len(backups) > self.backup_retention:
            old_backup = backups.pop(0)
            logger.info(f"Removing old backup: {old_backup}")
            shutil.rmtree(old_backup)
    
    async def auto_update_loop(self, check_interval: Optional[int] = None):
        """Automatic update check loop"""
        interval = check_interval or self.check_interval
        
        logger.info(f"Starting auto-update loop (interval: {interval}s)")
        
        while True:
            try:
                manifest = await self.check_for_updates()
                
                if manifest:
                    logger.info(f"Auto-update available: {manifest.version}")
                    
                    if not self.update_in_progress:
                        await self.execute_update(manifest)
                
                await self.cleanup_old_backups()
                
            except Exception as e:
                logger.error(f"Auto-update check failed: {e}")
            
            await asyncio.sleep(interval)
