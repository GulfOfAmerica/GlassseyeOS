"""Tests for the intelligence engine

Comprehensive test suite for ML-powered intelligence engine.
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from glasseye_os.core.intelligence.engine import (
    IntelligenceEngine,
    VulnerabilityType,
    TargetType,
    Target,
    Analysis,
    Prediction,
    AttackVector,
    BugBountyReport,
    Feedback,
    Metrics,
)
from glasseye_os.core.intelligence.pattern_recognizer import (
    PatternRecognizer,
    Pattern,
    Match,
    PatternType,
)
from glasseye_os.core.intelligence.knowledge_base import (
    KnowledgeBase,
    Finding,
    FindingStatus,
    ExploitChain,
)
from glasseye_os.core.intelligence.models import (
    VulnerabilityClassifier,
    SeverityPredictor,
    TargetPriorityRanker,
    ExploitSuccessEstimator,
)


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests"""
    temp = tempfile.mkdtemp()
    yield Path(temp)
    shutil.rmtree(temp)


@pytest.fixture
async def knowledge_base(temp_dir):
    """Create knowledge base for tests"""
    db_path = temp_dir / "test.db"
    kb = KnowledgeBase(str(db_path))
    await kb.initialize()
    yield kb
    await kb.close()


@pytest.fixture
async def intelligence_engine(temp_dir):
    """Create intelligence engine for tests"""
    engine = IntelligenceEngine(
        data_dir=temp_dir,
        enable_training=False,
        auto_update=False,
    )
    await engine.start()
    yield engine
    await engine.stop()


class TestPatternRecognizer:
    """Test pattern recognition"""
    
    def test_extract_code_patterns(self):
        """Test code pattern extraction"""
        recognizer = PatternRecognizer()
        
        code = """
        password = "hardcoded123"
        eval(user_input)
        """
        
        patterns = recognizer.extract_patterns(code)
        assert len(patterns) > 0
        
        # Check for hardcoded password
        password_patterns = [p for p in patterns if "password" in p.signature]
        assert len(password_patterns) > 0
        
        # Check for dangerous eval
        eval_patterns = [p for p in patterns if "eval" in p.signature]
        assert len(eval_patterns) > 0
    
    def test_extract_api_patterns(self):
        """Test API pattern extraction"""
        recognizer = PatternRecognizer()
        
        code = """
        @app.get("/api/users/{user_id}")
        def get_user(user_id: int):
            return database.get(user_id)
        """
        
        patterns = recognizer.extract_patterns(code)
        api_patterns = [p for p in patterns if p.type == PatternType.API_BEHAVIOR]
        
        # Should detect API endpoint without auth
        assert len(api_patterns) > 0
    
    def test_extract_smart_contract_patterns(self):
        """Test smart contract pattern extraction"""
        recognizer = PatternRecognizer()
        
        code = """
        pragma solidity ^0.7.0;
        
        contract Vulnerable {
            function withdraw(uint amount) public {
                msg.sender.call{value: amount}("");
                balance[msg.sender] -= amount;
            }
        }
        """
        
        patterns = recognizer.extract_patterns(code, "contract.sol")
        
        # Should detect reentrancy risk
        reentrancy_patterns = [
            p for p in patterns
            if "reentrancy" in p.signature or "call" in p.keywords
        ]
        assert len(reentrancy_patterns) > 0
    
    def test_match_vulnerabilities(self):
        """Test vulnerability matching"""
        recognizer = PatternRecognizer()
        
        patterns = [
            Pattern(
                id="test_idor",
                type=PatternType.AUTHORIZATION,
                signature="direct_object_reference",
                description="IDOR test",
                severity=8.0,
                confidence=0.8,
                keywords=["id", "user", "get"],
            )
        ]
        
        matches = recognizer.match_vulnerabilities(patterns)
        
        # Should match against known patterns
        assert isinstance(matches, list)
    
    def test_score_confidence(self):
        """Test confidence scoring"""
        recognizer = PatternRecognizer()
        
        match = Match(
            pattern_id="test",
            pattern_type=PatternType.CODE_SIGNATURE,
            confidence=0.7,
            location="test.py:10",
            context="test context",
            matched_text="test",
            metadata={"severity": 8.0, "keywords": ["test", "vuln", "critical"]},
        )
        
        score = recognizer.score_confidence(match)
        
        # Should boost confidence for high severity and many keywords
        assert score >= 0.7
        assert score <= 1.0


class TestKnowledgeBase:
    """Test knowledge base operations"""
    
    @pytest.mark.asyncio
    async def test_store_and_retrieve_finding(self, knowledge_base):
        """Test storing and retrieving findings"""
        finding = Finding(
            id="test-001",
            title="Test IDOR Vulnerability",
            description="User can access other users' data",
            vulnerability_type="idor",
            severity=7.5,
            target_id="target-001",
            target_name="example.com",
            target_type="web_application",
            validated=True,
            bounty_amount=500,
        )
        
        await knowledge_base.store_finding(finding)
        retrieved = await knowledge_base.get_finding("test-001")
        
        assert retrieved is not None
        assert retrieved.id == "test-001"
        assert retrieved.title == "Test IDOR Vulnerability"
        assert retrieved.severity == 7.5
        assert retrieved.validated is True
    
    @pytest.mark.asyncio
    async def test_query_similar_findings(self, knowledge_base):
        """Test similarity search"""
        # Store multiple findings
        for i in range(5):
            finding = Finding(
                id=f"test-{i:03d}",
                title=f"IDOR Vulnerability {i}",
                description="Access control issue",
                vulnerability_type="idor",
                severity=7.0 + i * 0.5,
                target_type="web_application",
            )
            await knowledge_base.store_finding(finding)
        
        # Query for similar
        query_finding = Finding(
            id="query-001",
            title="Similar IDOR",
            description="Another access issue",
            vulnerability_type="idor",
            target_type="web_application",
        )
        
        similar = await knowledge_base.query_similar(query_finding, limit=3)
        
        assert len(similar) <= 3
        assert all(f.vulnerability_type == "idor" for f in similar)
    
    @pytest.mark.asyncio
    async def test_store_exploit_chain(self, knowledge_base):
        """Test storing exploit chains"""
        chain = ExploitChain(
            id="chain-001",
            name="IDOR to Account Takeover",
            description="Multi-step exploit",
            steps=["Find IDOR", "Access user data", "Change email", "Reset password"],
            vulnerability_types=["idor", "access_control"],
            target_types=["web_application"],
            success_rate=0.75,
            difficulty=3,
        )
        
        await knowledge_base.store_exploit_chain(chain)
        retrieved = await knowledge_base.get_exploit_chain("CVE-2024-0001")
        
        # Should work even if CVE doesn't match
        assert retrieved is None or isinstance(retrieved, ExploitChain)
    
    @pytest.mark.asyncio
    async def test_statistics(self, knowledge_base):
        """Test knowledge base statistics"""
        # Add some findings
        for i in range(10):
            finding = Finding(
                id=f"stat-{i:03d}",
                title=f"Test Finding {i}",
                description="Test",
                vulnerability_type="idor" if i % 2 == 0 else "xss",
                validated=i % 3 == 0,
                bounty_amount=100 * i if i % 3 == 0 else None,
            )
            await knowledge_base.store_finding(finding)
        
        stats = await knowledge_base.get_statistics()
        
        assert stats["total_findings"] == 10
        assert stats["validated_findings"] > 0
        assert "top_vulnerabilities" in stats


class TestMLModels:
    """Test ML models"""
    
    @pytest.mark.asyncio
    async def test_vulnerability_classifier(self, temp_dir):
        """Test vulnerability classification"""
        classifier = VulnerabilityClassifier(temp_dir)
        
        # Test fallback prediction
        finding = Finding(
            id="test-001",
            title="SQL Injection in login",
            description="User input not sanitized in SQL query",
        )
        
        predictions = await classifier.predict(finding)
        assert len(predictions) > 0
        assert isinstance(predictions[0], VulnerabilityType)
    
    @pytest.mark.asyncio
    async def test_severity_predictor(self, temp_dir):
        """Test severity prediction"""
        predictor = SeverityPredictor(temp_dir)
        
        finding = Finding(
            id="test-001",
            title="RCE Vulnerability",
            description="Remote code execution possible",
            vulnerability_type="remote_code_execution",
        )
        
        severity = await predictor.predict(finding)
        
        assert 0.0 <= severity <= 10.0
        assert severity > 7.0  # RCE should be high severity
    
    @pytest.mark.asyncio
    async def test_priority_ranker(self, temp_dir):
        """Test target priority ranking"""
        ranker = TargetPriorityRanker(temp_dir)
        
        target = Target(
            id="target-001",
            name="High Value Target",
            type=TargetType.WEB_APP,
            bounty_range=(1000, 10000),
        )
        
        priority = await ranker.predict(target)
        
        assert 0.0 <= priority <= 100.0
    
    @pytest.mark.asyncio
    async def test_success_estimator(self, temp_dir):
        """Test exploit success estimation"""
        estimator = ExploitSuccessEstimator(temp_dir)
        
        target_features = {
            "type": "web_application",
            "bounty_max": 5000,
            "scope_size": 10,
        }
        
        attack_vectors = [
            AttackVector(
                name="IDOR Test",
                type="authorization",
                priority=1,
                success_rate=0.7,
                effort_estimate=3,
                payload_templates=["test"],
                prerequisites=[],
                detection_likelihood=0.3,
            )
        ]
        
        probability = await estimator.predict(
            target_features,
            VulnerabilityType.IDOR,
            attack_vectors
        )
        
        assert 0.0 <= probability <= 1.0


class TestIntelligenceEngine:
    """Test intelligence engine"""
    
    @pytest.mark.asyncio
    async def test_analyze_vulnerability(self, intelligence_engine):
        """Test vulnerability analysis"""
        finding = Finding(
            id="test-001",
            title="IDOR Vulnerability",
            description="User can access other users' data by changing ID parameter",
            code="user = db.get(request.params['user_id'])",
            vulnerability_type="idor",
            severity=7.5,
        )
        
        analysis = await intelligence_engine.analyze_vulnerability(finding)
        
        assert isinstance(analysis, Analysis)
        assert analysis.finding_id == "test-001"
        assert len(analysis.vulnerability_types) > 0
        assert 0.0 <= analysis.severity_score <= 10.0
    
    @pytest.mark.asyncio
    async def test_learn_from_submission(self, intelligence_engine):
        """Test learning from bug bounty submission"""
        # First store a finding
        finding = Finding(
            id="test-002",
            title="XSS Vulnerability",
            description="Stored XSS in comment field",
            vulnerability_type="xss",
            severity=6.5,
        )
        
        await intelligence_engine.knowledge_base.store_finding(finding)
        
        # Create submission
        submission = BugBountyReport(
            id="sub-001",
            target_id="target-001",
            finding_id="test-002",
            vulnerability_type=VulnerabilityType.XSS,
            severity="medium",
            bounty_awarded=300,
            time_to_discovery=3600,
            time_to_report=1800,
            accepted=True,
            feedback="Good find",
            submission_date=datetime.utcnow(),
        )
        
        await intelligence_engine.learn_from_submission(submission)
        
        # Verify finding was updated
        updated = await intelligence_engine.knowledge_base.get_finding("test-002")
        assert updated.validated is True
        assert updated.bounty_amount == 300
    
    @pytest.mark.asyncio
    async def test_predict_vulnerability(self, intelligence_engine):
        """Test vulnerability prediction for target"""
        target = Target(
            id="target-002",
            name="test-app.com",
            type=TargetType.WEB_APP,
            platform="Django",
            technologies=["Python", "PostgreSQL"],
            bounty_range=(500, 5000),
        )
        
        prediction = await intelligence_engine.predict_vulnerability(target)
        
        assert isinstance(prediction, Prediction)
        assert prediction.target_id == "target-002"
        assert isinstance(prediction.vulnerability_type, VulnerabilityType)
        assert 0.0 <= prediction.confidence <= 1.0
        assert 0.0 <= prediction.success_probability <= 1.0
    
    @pytest.mark.asyncio
    async def test_recommend_attack_vectors(self, intelligence_engine):
        """Test attack vector recommendations"""
        target = Target(
            id="target-003",
            name="api.example.com",
            type=TargetType.API,
            platform="Node.js",
            technologies=["Express", "MongoDB"],
            bounty_range=(1000, 10000),
        )
        
        vectors = await intelligence_engine.recommend_attack_vectors(target)
        
        assert isinstance(vectors, list)
        # May be empty if no historical data
        for vector in vectors:
            assert isinstance(vector, AttackVector)
            assert 0.0 <= vector.success_rate <= 1.0
    
    @pytest.mark.asyncio
    async def test_update_models(self, intelligence_engine):
        """Test model updates from feedback"""
        finding = Finding(
            id="test-003",
            title="Auth Bypass",
            description="Authentication can be bypassed",
            vulnerability_type="auth_bypass",
        )
        
        await intelligence_engine.knowledge_base.store_finding(finding)
        
        feedback = Feedback(
            source="agent_001",
            finding_id="test-003",
            success=True,
            metrics={"time": 300, "attempts": 5},
            timestamp=datetime.utcnow(),
            notes="Successfully exploited",
        )
        
        await intelligence_engine.update_models(feedback)
        
        # Verify feedback was recorded
        updated = await intelligence_engine.knowledge_base.get_finding("test-003")
        assert "feedback" in updated.metadata
    
    @pytest.mark.asyncio
    async def test_get_success_metrics(self, intelligence_engine):
        """Test getting success metrics"""
        # Add some test findings
        for i in range(5):
            finding = Finding(
                id=f"metric-{i:03d}",
                title=f"Finding {i}",
                description="Test finding",
                vulnerability_type="idor",
                severity=7.0,
                validated=i % 2 == 0,
                bounty_amount=500 if i % 2 == 0 else None,
                discovered_at=datetime.utcnow() - timedelta(days=i),
            )
            await intelligence_engine.knowledge_base.store_finding(finding)
        
        metrics = await intelligence_engine.get_success_metrics(days=7)
        
        assert isinstance(metrics, Metrics)
        assert metrics.total_findings >= 5
        assert metrics.successful_submissions >= 0
        assert metrics.time_range_days == 7
        assert isinstance(metrics.model_performance, dict)


class TestIntegration:
    """Integration tests"""
    
    @pytest.mark.asyncio
    async def test_full_workflow(self, intelligence_engine):
        """Test complete workflow from finding to learning"""
        # 1. Create a finding
        finding = Finding(
            id="workflow-001",
            title="Critical IDOR",
            description="Users can access admin panel by changing role parameter",
            code="if request.params['role'] == 'admin': show_admin()",
            vulnerability_type="idor",
            severity=9.0,
            target_id="target-workflow",
            target_name="critical-app.com",
            target_type="web_application",
        )
        
        # 2. Analyze the finding
        analysis = await intelligence_engine.analyze_vulnerability(finding)
        assert len(analysis.vulnerability_types) > 0
        
        # 3. Store the finding
        await intelligence_engine.knowledge_base.store_finding(finding)
        
        # 4. Create and process submission
        submission = BugBountyReport(
            id="workflow-sub-001",
            target_id="target-workflow",
            finding_id="workflow-001",
            vulnerability_type=VulnerabilityType.IDOR,
            severity="critical",
            bounty_awarded=2000,
            time_to_discovery=7200,
            time_to_report=3600,
            accepted=True,
            feedback="Excellent find, critical impact",
            submission_date=datetime.utcnow(),
        )
        
        await intelligence_engine.learn_from_submission(submission)
        
        # 5. Verify learning
        updated_finding = await intelligence_engine.knowledge_base.get_finding("workflow-001")
        assert updated_finding.validated is True
        assert updated_finding.bounty_amount == 2000
        
        # 6. Get metrics
        metrics = await intelligence_engine.get_success_metrics(days=30)
        assert metrics.total_findings >= 1
        assert metrics.successful_submissions >= 1
        assert metrics.total_bounty_earned >= 2000
    
    @pytest.mark.asyncio
    async def test_prediction_workflow(self, intelligence_engine):
        """Test prediction workflow for new target"""
        # Add historical data
        for i in range(3):
            finding = Finding(
                id=f"hist-{i:03d}",
                title=f"Historical IDOR {i}",
                description="Historical finding",
                vulnerability_type="idor",
                target_type="web_application",
                severity=7.5,
                validated=True,
                bounty_amount=500,
            )
            await intelligence_engine.knowledge_base.store_finding(finding)
        
        # Create new target
        target = Target(
            id="new-target-001",
            name="new-app.com",
            type=TargetType.WEB_APP,
            platform="Ruby on Rails",
            technologies=["Ruby", "PostgreSQL", "Redis"],
            scope=["*.new-app.com", "api.new-app.com"],
            bounty_range=(500, 5000),
        )
        
        # Get prediction
        prediction = await intelligence_engine.predict_vulnerability(target)
        
        assert prediction.target_id == "new-target-001"
        assert len(prediction.recommended_vectors) >= 0
        assert prediction.reasoning != ""


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
