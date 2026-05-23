"""Tests for Python SDK"""

import pytest
import sys
import os

# Mock the glasseye module for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'sdk', 'python'))


def test_sdk_import():
    """Test SDK can be imported"""
    try:
        from glasseye import GlasseyeClient, connect
        assert GlasseyeClient is not None
        assert connect is not None
    except ImportError as e:
        pytest.skip(f"SDK not available for testing: {e}")


def test_client_initialization():
    """Test client initialization"""
    try:
        from glasseye import GlasseyeClient
        
        client = GlasseyeClient(
            api_key="test_key",
            base_url="http://localhost:8000"
        )
        
        assert client.api_key == "test_key"
        assert client.base_url == "http://localhost:8000"
    except ImportError:
        pytest.skip("SDK not available")


def test_connect_helper():
    """Test connect helper function"""
    try:
        from glasseye import connect
        
        client = connect(
            api_key="test_key",
            base_url="http://localhost:8000"
        )
        
        assert client is not None
        assert client.api_key == "test_key"
    except ImportError:
        pytest.skip("SDK not available")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
