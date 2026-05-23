"""Tests for Glasseye API endpoints"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from api.server import app
from api.auth import DEFAULT_API_KEY


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Get authentication headers"""
    return {"X-API-Key": DEFAULT_API_KEY.key}


class TestHealthCheck:
    """Test health check endpoints"""
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Glasseye AI OS API"
        assert "docs" in data
        assert "redoc" in data


class TestAuthentication:
    """Test authentication"""
    
    def test_missing_api_key(self, client):
        """Test request without API key"""
        response = client.get("/api/v1/scans")
        assert response.status_code == 401
    
    def test_invalid_api_key(self, client):
        """Test request with invalid API key"""
        headers = {"X-API-Key": "invalid_key"}
        response = client.get("/api/v1/scans", headers=headers)
        assert response.status_code == 401
    
    def test_valid_api_key(self, client, auth_headers):
        """Test request with valid API key"""
        response = client.get("/api/v1/scans", headers=auth_headers)
        assert response.status_code == 200


class TestScanEndpoints:
    """Test scan endpoints"""
    
    def test_start_scan(self, client, auth_headers):
        """Test starting a scan"""
        data = {
            "target": "https://example.com",
            "vectors": ["sql_injection", "xss"],
            "priority": 5
        }
        response = client.post("/api/v1/scans/start", json=data, headers=auth_headers)
        assert response.status_code == 200
        
        scan = response.json()
        assert scan["target"] == data["target"]
        assert scan["vectors"] == data["vectors"]
        assert scan["status"] == "pending"
        assert "id" in scan
        
        return scan["id"]
    
    def test_get_scan(self, client, auth_headers):
        """Test getting scan details"""
        # Start scan first
        scan_id = self.test_start_scan(client, auth_headers)
        
        # Get scan
        response = client.get(f"/api/v1/scans/{scan_id}", headers=auth_headers)
        assert response.status_code == 200
        
        scan = response.json()
        assert scan["id"] == scan_id
        assert "status" in scan
        assert "progress" in scan
    
    def test_get_nonexistent_scan(self, client, auth_headers):
        """Test getting non-existent scan"""
        response = client.get("/api/v1/scans/nonexistent", headers=auth_headers)
        assert response.status_code == 404
    
    def test_list_scans(self, client, auth_headers):
        """Test listing scans"""
        # Start a scan
        self.test_start_scan(client, auth_headers)
        
        # List scans
        response = client.get("/api/v1/scans", headers=auth_headers)
        assert response.status_code == 200
        
        scans = response.json()
        assert isinstance(scans, list)
        assert len(scans) > 0
    
    def test_cancel_scan(self, client, auth_headers):
        """Test cancelling a scan"""
        # Start scan
        scan_id = self.test_start_scan(client, auth_headers)
        
        # Cancel scan
        response = client.delete(f"/api/v1/scans/{scan_id}", headers=auth_headers)
        assert response.status_code == 200
        
        result = response.json()
        assert result["scan_id"] == scan_id
        
        # Verify scan is cancelled
        response = client.get(f"/api/v1/scans/{scan_id}", headers=auth_headers)
        scan = response.json()
        assert scan["status"] == "cancelled"


class TestAgentEndpoints:
    """Test agent endpoints"""
    
    def test_create_agent(self, client, auth_headers):
        """Test creating an agent"""
        data = {
            "name": "Test Scanner",
            "agent_type": "security_scanner",
            "capabilities": ["sql_injection", "xss"],
            "config": {},
            "max_concurrent_tasks": 5
        }
        response = client.post("/api/v1/agents/create", json=data, headers=auth_headers)
        assert response.status_code == 200
        
        agent = response.json()
        assert agent["name"] == data["name"]
        assert agent["agent_type"] == data["agent_type"]
        assert agent["status"] == "idle"
        assert "id" in agent
        
        return agent["id"]
    
    def test_list_agents(self, client, auth_headers):
        """Test listing agents"""
        response = client.get("/api/v1/agents", headers=auth_headers)
        assert response.status_code == 200
        
        agents = response.json()
        assert isinstance(agents, list)
    
    def test_get_agent(self, client, auth_headers):
        """Test getting agent details"""
        agent_id = self.test_create_agent(client, auth_headers)
        
        response = client.get(f"/api/v1/agents/{agent_id}", headers=auth_headers)
        assert response.status_code == 200
        
        agent = response.json()
        assert agent["id"] == agent_id
    
    def test_execute_agent_task(self, client, auth_headers):
        """Test executing agent task"""
        agent_id = self.test_create_agent(client, auth_headers)
        
        task_data = {
            "task_type": "scan",
            "parameters": {"target": "https://example.com"},
            "timeout": 300,
            "priority": 5
        }
        
        response = client.post(
            f"/api/v1/agents/{agent_id}/execute",
            json=task_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        
        result = response.json()
        assert result["agent_id"] == agent_id
        assert "task_id" in result
        assert result["status"] in ["running", "completed"]


class TestFindingEndpoints:
    """Test finding endpoints"""
    
    def test_list_findings(self, client, auth_headers):
        """Test listing findings"""
        response = client.get("/api/v1/findings", headers=auth_headers)
        assert response.status_code == 200
        
        findings = response.json()
        assert isinstance(findings, list)
    
    def test_list_findings_with_filters(self, client, auth_headers):
        """Test listing findings with filters"""
        params = {
            "severity": "high",
            "limit": 10,
            "offset": 0
        }
        response = client.get("/api/v1/findings", params=params, headers=auth_headers)
        assert response.status_code == 200
        
        findings = response.json()
        assert isinstance(findings, list)


class TestMetricsEndpoints:
    """Test metrics endpoints"""
    
    def test_system_metrics(self, client, auth_headers):
        """Test system metrics"""
        response = client.get("/api/v1/metrics/system", headers=auth_headers)
        assert response.status_code == 200
        
        metrics = response.json()
        assert "cpu_percent" in metrics
        assert "memory_percent" in metrics
        assert "disk_percent" in metrics
        assert "active_scans" in metrics
        assert "active_agents" in metrics
        assert "total_findings" in metrics
    
    def test_revenue_report(self, client, auth_headers):
        """Test revenue report"""
        response = client.get("/api/v1/metrics/revenue", headers=auth_headers)
        assert response.status_code == 200
        
        report = response.json()
        assert "period" in report
        assert "total_bounties" in report
        assert "total_revenue" in report
        assert "revenue_by_severity" in report
    
    def test_agent_metrics(self, client, auth_headers):
        """Test agent metrics"""
        response = client.get("/api/v1/metrics/agents", headers=auth_headers)
        assert response.status_code == 200
        
        metrics = response.json()
        assert isinstance(metrics, list)


class TestAPIKeyManagement:
    """Test API key management"""
    
    def test_create_api_key(self, client, auth_headers):
        """Test creating API key"""
        data = {
            "name": "Test Key",
            "role": "operator",
            "expires_in_days": 30
        }
        response = client.post("/api/v1/auth/api-key", json=data, headers=auth_headers)
        assert response.status_code == 200
        
        api_key = response.json()
        assert api_key["name"] == data["name"]
        assert api_key["role"] == data["role"]
        assert "key" in api_key
    
    def test_list_api_keys(self, client, auth_headers):
        """Test listing API keys"""
        response = client.get("/api/v1/auth/api-keys", headers=auth_headers)
        assert response.status_code == 200
        
        keys = response.json()
        assert isinstance(keys, list)
        assert len(keys) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
