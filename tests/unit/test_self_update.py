"""Comprehensive tests for self-update system"""

import asyncio
import json
import tempfile
import tarfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from glasseye_os.core.self_update import (
    SelfUpdateManager,
    SemanticVersion,
    UpdateChannel,
    UpdateManifest,
    UpdateStatus,
    BackupSnapshot,
    UpdateRecord,
    TimeWindow,
)


@pytest.fixture
def temp_base_dir(tmp_path):
    """Create temporary base directory structure"""
    base_dir = tmp_path / "glasseye_os_test"
    base_dir.mkdir()
    
    (base_dir / "glasseye_os").mkdir()
    (base_dir / "glasseye_os" / "core").mkdir(parents=True)
    (base_dir / "glasseye_os" / "core" / "system.py").write_text("# test")
    (base_dir / "glasseye_os" / "core" / "config.py").write_text("# test")
    (base_dir / "glasseye_os" / "core" / "orchestration").mkdir(parents=True)
    (base_dir / "glasseye_os" / "core" / "orchestration" / "tasks.py").write_text("# test")
    
    (base_dir / "pyproject.toml").write_text('version = "1.0.0"')
    
    (base_dir / "config").mkdir()
    (base_dir / "data").mkdir()
    
    return base_dir


@pytest.fixture
def update_manager(temp_base_dir):
    """Create update manager instance"""
    return SelfUpdateManager(
        base_dir=temp_base_dir,
        github_repo="test/test-repo",
        update_channel=UpdateChannel.STABLE,
    )


class TestSemanticVersion:
    """Test semantic versioning"""
    
    def test_parse_version(self):
        """Test version parsing"""
        v = SemanticVersion.parse("1.2.3")
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3
        assert v.prerelease is None
        assert v.build is None
    
    def test_parse_prerelease(self):
        """Test prerelease version parsing"""
        v = SemanticVersion.parse("1.2.3-beta.1")
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3
        assert v.prerelease == "beta.1"
    
    def test_parse_build(self):
        """Test build metadata parsing"""
        v = SemanticVersion.parse("1.2.3+build.123")
        assert v.build == "build.123"
    
    def test_version_string(self):
        """Test version string representation"""
        v = SemanticVersion(1, 2, 3, "beta", "build")
        assert str(v) == "1.2.3-beta+build"
    
    def test_version_comparison(self):
        """Test version comparison"""
        v1 = SemanticVersion(1, 0, 0)
        v2 = SemanticVersion(1, 0, 1)
        v3 = SemanticVersion(1, 1, 0)
        v4 = SemanticVersion(2, 0, 0)
        
        assert v1 < v2 < v3 < v4
    
    def test_prerelease_comparison(self):
        """Test prerelease version comparison"""
        v1 = SemanticVersion(1, 0, 0, "alpha")
        v2 = SemanticVersion(1, 0, 0, "beta")
        v3 = SemanticVersion(1, 0, 0)
        
        assert v1 < v2 < v3


class TestUpdateManifest:
    """Test update manifest"""
    
    def test_to_dict(self):
        """Test manifest serialization"""
        manifest = UpdateManifest(
            version=SemanticVersion(1, 2, 3),
            channel=UpdateChannel.STABLE,
            release_date=datetime(2024, 1, 1),
            changelog="Test changelog",
            download_url="https://example.com/update.tar.gz",
            checksum="abc123",
        )
        
        data = manifest.to_dict()
        assert data["version"] == "1.2.3"
        assert data["channel"] == "stable"
        assert data["download_url"] == "https://example.com/update.tar.gz"
    
    def test_from_dict(self):
        """Test manifest deserialization"""
        data = {
            "version": "1.2.3",
            "channel": "stable",
            "release_date": "2024-01-01T00:00:00",
            "changelog": "Test",
            "download_url": "https://example.com/update.tar.gz",
            "checksum": "abc123",
        }
        
        manifest = UpdateManifest.from_dict(data)
        assert manifest.version.major == 1
        assert manifest.channel == UpdateChannel.STABLE
        assert manifest.download_url == "https://example.com/update.tar.gz"


class TestTimeWindow:
    """Test time window scheduling"""
    
    def test_is_within_window(self):
        """Test time window check"""
        window = TimeWindow(
            start_hour=2,
            start_minute=0,
            end_hour=4,
            end_minute=0,
        )
        
        dt_in = datetime(2024, 1, 1, 3, 0)
        dt_out = datetime(2024, 1, 1, 5, 0)
        
        assert window.is_within_window(dt_in)
        assert not window.is_within_window(dt_out)
    
    def test_overnight_window(self):
        """Test overnight time window"""
        window = TimeWindow(
            start_hour=22,
            start_minute=0,
            end_hour=2,
            end_minute=0,
        )
        
        dt_in_1 = datetime(2024, 1, 1, 23, 0)
        dt_in_2 = datetime(2024, 1, 1, 1, 0)
        dt_out = datetime(2024, 1, 1, 3, 0)
        
        assert window.is_within_window(dt_in_1)
        assert window.is_within_window(dt_in_2)
        assert not window.is_within_window(dt_out)
    
    def test_days_of_week(self):
        """Test day of week filtering"""
        window = TimeWindow(
            start_hour=0,
            start_minute=0,
            end_hour=23,
            end_minute=59,
            days_of_week=[5, 6],  # Saturday, Sunday
        )
        
        dt_weekday = datetime(2024, 1, 1, 12, 0)  # Monday
        dt_weekend = datetime(2024, 1, 6, 12, 0)  # Saturday
        
        assert not window.is_within_window(dt_weekday)
        assert window.is_within_window(dt_weekend)


class TestSelfUpdateManager:
    """Test self-update manager"""
    
    def test_initialization(self, update_manager, temp_base_dir):
        """Test manager initialization"""
        assert update_manager.base_dir == temp_base_dir
        assert update_manager.update_channel == UpdateChannel.STABLE
        assert update_manager.updates_dir.exists()
        assert update_manager.backups_dir.exists()
    
    def test_get_current_version(self, update_manager):
        """Test current version detection"""
        version = update_manager._get_current_version()
        assert version.major == 1
        assert version.minor == 0
        assert version.patch == 0
    
    @pytest.mark.asyncio
    async def test_check_for_updates_no_updates(self, update_manager):
        """Test update check when no updates available"""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {
                "tag_name": "v0.9.0",
                "draft": False,
                "prerelease": False,
                "published_at": "2024-01-01T00:00:00Z",
                "body": "Old version",
                "assets": [],
            }
        ])
        
        with patch("aiohttp.ClientSession.get") as mock_get:
            mock_get.return_value.__aenter__.return_value = mock_response
            
            manifest = await update_manager.check_for_updates()
            assert manifest is None
    
    @pytest.mark.asyncio
    async def test_check_for_updates_available(self, update_manager):
        """Test update check when updates available"""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {
                "tag_name": "v2.0.0",
                "draft": False,
                "prerelease": False,
                "published_at": "2024-01-01T00:00:00Z",
                "body": "New version",
                "assets": [],
                "tarball_url": "https://example.com/tarball",
            }
        ])
        
        with patch("aiohttp.ClientSession.get") as mock_get:
            mock_get.return_value.__aenter__.return_value = mock_response
            
            manifest = await update_manager.check_for_updates()
            assert manifest is not None
            assert manifest.version.major == 2
            assert manifest.version.minor == 0
            assert manifest.version.patch == 0
    
    @pytest.mark.asyncio
    async def test_download_update(self, update_manager):
        """Test update download"""
        manifest = UpdateManifest(
            version=SemanticVersion(2, 0, 0),
            channel=UpdateChannel.STABLE,
            release_date=datetime.now(),
            changelog="Test",
            download_url="https://example.com/update.tar.gz",
        )
        
        mock_response = MagicMock()
        mock_response.status = 200
        async def _aiter_chunks(n):
            yield b"test data"
        mock_response.content.iter_chunked = _aiter_chunks
        
        with patch("aiohttp.ClientSession.get") as mock_get:
            mock_get.return_value.__aenter__.return_value = mock_response
            
            update_path = await update_manager.download_update(manifest)
            assert update_path.exists()
            assert "glasseye-os-2.0.0.tar.gz" in str(update_path)
    
    def test_verify_update_missing_file(self, update_manager):
        """Test verification of missing file"""
        fake_path = Path("/nonexistent/file.tar.gz")
        result = update_manager.verify_update(fake_path)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_backup_system(self, update_manager, temp_base_dir):
        """Test system backup creation"""
        snapshot = await update_manager.backup_system()
        
        assert snapshot.snapshot_id.startswith("backup_")
        assert snapshot.backup_path.exists()
        assert (snapshot.backup_path / "core").exists()
        assert (snapshot.backup_path / "metadata.json").exists()
        assert snapshot.version == update_manager.current_version
    
    @pytest.mark.asyncio
    async def test_backup_with_database(self, update_manager, temp_base_dir):
        """Test backup with database"""
        db_path = temp_base_dir / "data" / "glasseye.db"
        db_path.write_text("test database")
        
        snapshot = await update_manager.backup_system()
        
        assert snapshot.database_backup is not None
        assert snapshot.database_backup.exists()
    
    @pytest.mark.asyncio
    async def test_rollback_update(self, update_manager, temp_base_dir):
        """Test update rollback"""
        snapshot = await update_manager.backup_system()
        
        (temp_base_dir / "glasseye_os" / "core" / "new_file.py").write_text("new")
        
        result = await update_manager.rollback_update(snapshot)
        assert result is True
        assert not (temp_base_dir / "glasseye_os" / "core" / "new_file.py").exists()
    
    def test_get_update_history_empty(self, update_manager):
        """Test empty update history"""
        history = update_manager.get_update_history()
        assert history == []
    
    @pytest.mark.asyncio
    async def test_save_update_record(self, update_manager):
        """Test saving update record"""
        record = UpdateRecord(
            update_id="test_update",
            version_from=SemanticVersion(1, 0, 0),
            version_to=SemanticVersion(2, 0, 0),
            status=UpdateStatus.COMPLETED,
            started_at=datetime.now(),
            completed_at=datetime.now(),
        )
        
        await update_manager._save_update_record(record)
        
        assert update_manager.history_file.exists()
        
        history = update_manager.get_update_history()
        assert len(history) == 1
        assert history[0].update_id == "test_update"
    
    @pytest.mark.asyncio
    async def test_cleanup_old_backups(self, update_manager):
        """Test old backup cleanup"""
        for i in range(7):
            backup_dir = update_manager.backups_dir / f"backup_{i}"
            backup_dir.mkdir()
        
        update_manager.backup_retention = 5
        await update_manager.cleanup_old_backups()
        
        remaining = list(update_manager.backups_dir.iterdir())
        assert len(remaining) == 5
    
    @pytest.mark.asyncio
    async def test_validate_update_success(self, update_manager, temp_base_dir):
        """Test successful update validation"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stdout = "OK\n"
            
            result = await update_manager._validate_update()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_update_missing_module(self, update_manager, temp_base_dir):
        """Test validation with missing module"""
        (temp_base_dir / "glasseye_os" / "core" / "system.py").unlink()
        
        result = await update_manager._validate_update()
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_update_import_failure(self, update_manager):
        """Test validation with import failure"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 1
            mock_run.return_value.stderr = "Import error"
            
            result = await update_manager._validate_update()
            assert result is False


class TestUpdateExecution:
    """Test complete update execution workflow"""
    
    @pytest.mark.asyncio
    async def test_execute_update_success(self, update_manager, temp_base_dir):
        """Test successful update execution"""
        manifest = UpdateManifest(
            version=SemanticVersion(2, 0, 0),
            channel=UpdateChannel.STABLE,
            release_date=datetime.now(),
            changelog="Test update",
            download_url="https://example.com/update.tar.gz",
            checksum="abc123",
        )
        
        with patch.object(update_manager, "download_update") as mock_download, \
             patch.object(update_manager, "verify_update") as mock_verify, \
             patch.object(update_manager, "backup_system") as mock_backup, \
             patch.object(update_manager, "apply_update") as mock_apply, \
             patch.object(update_manager, "_validate_update") as mock_validate:
            
            mock_download.return_value = Path("/tmp/update.tar.gz")
            mock_verify.return_value = True
            mock_backup.return_value = BackupSnapshot(
                snapshot_id="test_snapshot",
                timestamp=datetime.now(),
                version=SemanticVersion(1, 0, 0),
                backup_path=temp_base_dir / "backups" / "test",
            )
            mock_apply.return_value = True
            mock_validate.return_value = True
            
            record = await update_manager.execute_update(manifest)
            
            assert record.status == UpdateStatus.COMPLETED
            assert record.version_to == manifest.version
            assert record.error is None
    
    @pytest.mark.asyncio
    async def test_execute_update_verification_failure(self, update_manager):
        """Test update execution with verification failure"""
        manifest = UpdateManifest(
            version=SemanticVersion(2, 0, 0),
            channel=UpdateChannel.STABLE,
            release_date=datetime.now(),
            changelog="Test",
            download_url="https://example.com/update.tar.gz",
            checksum="abc123",
        )
        
        with patch.object(update_manager, "download_update") as mock_download, \
             patch.object(update_manager, "verify_update") as mock_verify:
            
            mock_download.return_value = Path("/tmp/update.tar.gz")
            mock_verify.return_value = False
            
            record = await update_manager.execute_update(manifest)
            
            assert record.status == UpdateStatus.FAILED
            assert "verification" in record.error.lower()
    
    @pytest.mark.asyncio
    async def test_execute_update_with_rollback(self, update_manager, temp_base_dir):
        """Test update execution with rollback"""
        manifest = UpdateManifest(
            version=SemanticVersion(2, 0, 0),
            channel=UpdateChannel.STABLE,
            release_date=datetime.now(),
            changelog="Test",
            download_url="https://example.com/update.tar.gz",
        )
        
        with patch.object(update_manager, "download_update", new_callable=AsyncMock) as mock_download, \
             patch.object(update_manager, "verify_update") as mock_verify, \
             patch.object(update_manager, "backup_system", new_callable=AsyncMock) as mock_backup, \
             patch.object(update_manager, "apply_update", new_callable=AsyncMock) as mock_apply, \
             patch.object(update_manager, "_validate_update", new_callable=AsyncMock) as mock_validate, \
             patch.object(update_manager, "rollback_update", new_callable=AsyncMock) as mock_rollback:
            
            mock_download.return_value = Path("/tmp/update.tar.gz")
            mock_verify.return_value = True
            mock_backup.return_value = BackupSnapshot(
                snapshot_id="test_snapshot",
                timestamp=datetime.now(),
                version=SemanticVersion(1, 0, 0),
                backup_path=temp_base_dir / "backups" / "test",
            )
            mock_apply.return_value = True
            mock_validate.return_value = False
            mock_rollback.return_value = True
            
            record = await update_manager.execute_update(manifest)
            
            assert record.status == UpdateStatus.ROLLED_BACK
            mock_rollback.assert_called_once()


class TestIntegration:
    """Integration tests"""
    
    @pytest.mark.asyncio
    async def test_full_update_workflow(self, temp_base_dir):
        """Test complete update workflow end-to-end"""
        manager = SelfUpdateManager(
            base_dir=temp_base_dir,
            github_repo="test/test-repo",
        )
        
        original_version = manager.current_version
        
        snapshot = await manager.backup_system()
        assert snapshot.backup_path.exists()
        
        history = manager.get_update_history()
        assert len(history) == 0
        
        await manager.cleanup_old_backups()
    
    @pytest.mark.asyncio
    async def test_config_persistence(self, temp_base_dir):
        """Test configuration save/load"""
        manager1 = SelfUpdateManager(
            base_dir=temp_base_dir,
            update_channel=UpdateChannel.BETA,
            backup_retention=10,
        )
        
        manager1._save_config()
        
        manager2 = SelfUpdateManager(base_dir=temp_base_dir)
        
        assert manager2.update_channel == UpdateChannel.BETA
        assert manager2.backup_retention == 10
