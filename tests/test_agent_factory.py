"""
Test suite for Glasseye AI OS Agent Factory
Comprehensive tests for dynamic agent generation, validation, and deployment
"""

import pytest
import asyncio
from pathlib import Path
import tempfile
import shutil

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "core"))

from agent_factory import (
    AgentFactory,
    SkillBuilder,
    AgentSpec,
    TemplateType,
    ValidationLevel,
    ValidationReport,
    DeploymentResult,
    quick_create_agent
)


class TestAgentSpec:
    """Test AgentSpec data class"""
    
    def test_valid_spec(self):
        """Test creating valid spec"""
        spec = AgentSpec(
            name="test-agent",
            description="Test agent",
            template_type=TemplateType.SECURITY_TESTER,
            target_domain="testing",
            capabilities=["test-cap"],
            trigger_phrases=["trigger 1", "trigger 2", "trigger 3"]
        )
        assert spec.name == "test-agent"
        assert len(spec.trigger_phrases) == 3
    
    def test_invalid_name(self):
        """Test spec with invalid name"""
        with pytest.raises(ValueError, match="Invalid agent name"):
            AgentSpec(
                name="Invalid_Name!",
                description="Test",
                template_type=TemplateType.SECURITY_TESTER,
                target_domain="test",
                capabilities=["cap"],
                trigger_phrases=["t1", "t2", "t3"]
            )
    
    def test_insufficient_triggers(self):
        """Test spec with too few trigger phrases"""
        with pytest.raises(ValueError, match="at least 3 trigger phrases"):
            AgentSpec(
                name="test-agent",
                description="Test",
                template_type=TemplateType.SECURITY_TESTER,
                target_domain="test",
                capabilities=["cap"],
                trigger_phrases=["t1", "t2"]
            )


class TestSkillBuilder:
    """Test SkillBuilder functionality"""
    
    @pytest.fixture
    def temp_templates_dir(self):
        """Create temporary templates directory"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def skill_builder(self, temp_templates_dir):
        """Create SkillBuilder instance"""
        return SkillBuilder(temp_templates_dir)
    
    @pytest.fixture
    def sample_spec(self):
        """Create sample AgentSpec"""
        return AgentSpec(
            name="github-actions-scanner",
            description="Scans GitHub Actions workflows for security issues",
            template_type=TemplateType.SECURITY_TESTER,
            target_domain="github-actions",
            capabilities=["workflow-scan", "secret-detection"],
            trigger_phrases=[
                "scan GitHub Actions",
                "audit workflow security",
                "check Actions for vulnerabilities"
            ]
        )
    
    def test_generate_skill_md(self, skill_builder, sample_spec):
        """Test SKILL.md generation"""
        skill_md = skill_builder.generate_skill_md(sample_spec)
        
        assert "github-actions-scanner" in skill_md
        assert "GitHub Actions" in skill_md
        assert "scan GitHub Actions" in skill_md
    
    def test_generate_agent_class(self, skill_builder, sample_spec):
        """Test agent class generation"""
        agent_code = skill_builder.generate_agent_class(sample_spec)
        
        assert "class GithubActionsScannerAgent(Agent):" in agent_code
        assert "github-actions" in agent_code
        assert "async def execute" in agent_code
        assert "workflow-scan" in agent_code
    
    def test_generate_test_suite(self, skill_builder, sample_spec):
        """Test test suite generation"""
        test_code = skill_builder.generate_test_suite(sample_spec)
        
        assert "class TestGithubActionsScannerAgent:" in test_code
        assert "def test_initialization" in test_code
        assert "@pytest.mark.asyncio" in test_code


class TestAgentFactory:
    """Test AgentFactory functionality"""
    
    @pytest.fixture
    def temp_workspace(self):
        """Create temporary workspace"""
        temp_dir = Path(tempfile.mkdtemp())
        
        # Create structure
        (temp_dir / "core").mkdir()
        (temp_dir / "templates" / "agents").mkdir(parents=True)
        (temp_dir / "agents").mkdir()
        
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def factory(self, temp_workspace):
        """Create AgentFactory instance"""
        return AgentFactory(
            core_dir=temp_workspace,
            templates_dir=temp_workspace / "templates" / "agents",
            skills_dir=temp_workspace / "skills"
        )
    
    @pytest.fixture
    def sample_spec(self):
        """Create sample spec"""
        return AgentSpec(
            name="api-security-tester",
            description="Tests API security",
            template_type=TemplateType.API_FUZZER,
            target_domain="rest-api",
            capabilities=["endpoint-fuzzing", "auth-testing"],
            trigger_phrases=[
                "fuzz API endpoints",
                "test API security",
                "scan REST API"
            ]
        )
    
    @pytest.mark.asyncio
    async def test_create_agent_success(self, factory, sample_spec):
        """Test successful agent creation"""
        result = await factory.create_agent(
            sample_spec,
            validation_level=ValidationLevel.MINIMAL,
            auto_deploy=False
        )
        
        assert result.success is True
        assert result.agent_name == "api-security-tester"
        assert result.agent_path.exists()
        assert result.validation_report.passed is True
    
    @pytest.mark.asyncio
    async def test_create_agent_with_deployment(self, factory, sample_spec):
        """Test agent creation with deployment"""
        result = await factory.create_agent(
            sample_spec,
            validation_level=ValidationLevel.MINIMAL,
            auto_deploy=True
        )
        
        assert result.success is True
        assert result.skill_path is not None
        assert result.skill_path.exists()
        assert (result.skill_path / "SKILL.md").exists()
    
    @pytest.mark.asyncio
    async def test_validate_agent_minimal(self, factory, sample_spec):
        """Test minimal validation"""
        # Create agent first
        result = await factory.create_agent(
            sample_spec,
            validation_level=ValidationLevel.MINIMAL,
            auto_deploy=False
        )
        
        # Validate
        validation = await factory.validate_agent(
            result.agent_path,
            ValidationLevel.MINIMAL
        )
        
        assert validation.passed is True
        assert "agent_file_exists" in validation.checks
        assert "python_syntax" in validation.checks
    
    def test_list_templates(self, factory, temp_workspace):
        """Test listing templates"""
        # Create some templates
        templates_dir = temp_workspace / "templates" / "agents"
        (templates_dir / "test-template").mkdir()
        (templates_dir / "another-template").mkdir()
        
        templates = factory.list_templates()
        
        assert "test" in templates
        assert "another" in templates
    
    def test_get_template_info(self, factory, temp_workspace):
        """Test getting template info"""
        # Create template with files
        template_dir = temp_workspace / "templates" / "agents" / "test-template"
        template_dir.mkdir(parents=True)
        (template_dir / "README.md").write_text("Test")
        (template_dir / "__init__.py").write_text("")
        
        info = factory.get_template_info("test")
        
        assert info is not None
        assert info['name'] == "test"
        assert len(info['files']) == 2


class TestValidationReport:
    """Test ValidationReport functionality"""
    
    def test_add_check_success(self):
        """Test adding successful check"""
        report = ValidationReport(
            passed=True,
            level=ValidationLevel.STANDARD,
            timestamp=None
        )
        
        report.add_check("test_check", True, "Success message")
        
        assert report.checks["test_check"] is True
        assert len(report.errors) == 0
        assert len(report.warnings) == 1
    
    def test_add_check_failure(self):
        """Test adding failed check"""
        report = ValidationReport(
            passed=True,
            level=ValidationLevel.STANDARD,
            timestamp=None
        )
        
        report.add_check("test_check", False, "Error message")
        
        assert report.checks["test_check"] is False
        assert len(report.errors) == 1
        assert "Error message" in report.errors[0]
    
    def test_summary(self):
        """Test summary generation"""
        report = ValidationReport(
            passed=True,
            level=ValidationLevel.STANDARD,
            timestamp=None
        )
        
        report.add_check("check1", True)
        report.add_check("check2", True)
        report.add_check("check3", False, "Failed")
        
        summary = report.summary()
        
        assert "2/3 checks passed" in summary
        assert "Errors: 1" in summary


class TestQuickCreateAgent:
    """Test quick_create_agent convenience function"""
    
    @pytest.mark.asyncio
    async def test_quick_create(self, tmp_path):
        """Test quick agent creation"""
        # This would create in actual locations, so we skip in CI
        # In real use:
        # result = await quick_create_agent(
        #     name="test-scanner",
        #     description="Test security scanner",
        #     template_type="security-tester",
        #     target_domain="testing",
        #     capabilities=["scan", "analyze"],
        #     trigger_phrases=["scan test", "analyze test", "test security"]
        # )
        # assert result.success
        pass


class TestIntegration:
    """Integration tests for full workflows"""
    
    @pytest.mark.asyncio
    async def test_full_agent_lifecycle(self, tmp_path):
        """Test complete agent creation, validation, and deployment"""
        # Set up factory
        core_dir = tmp_path / "glasseye"
        core_dir.mkdir()
        (core_dir / "core").mkdir()
        (core_dir / "templates" / "agents").mkdir(parents=True)
        (core_dir / "agents").mkdir()
        
        factory = AgentFactory(
            core_dir=core_dir,
            templates_dir=core_dir / "templates" / "agents",
            skills_dir=tmp_path / "skills"
        )
        
        # Create spec
        spec = AgentSpec(
            name="integration-test-agent",
            description="Integration test agent",
            template_type=TemplateType.SECURITY_TESTER,
            target_domain="integration-testing",
            capabilities=["test-capability"],
            trigger_phrases=["test 1", "test 2", "test 3"]
        )
        
        # Create and deploy
        result = await factory.create_agent(
            spec,
            validation_level=ValidationLevel.MINIMAL,
            auto_deploy=True
        )
        
        # Verify results
        assert result.success is True
        assert result.agent_path.exists()
        assert result.skill_path.exists()
        assert result.validation_report.passed is True
        
        # Verify files
        agent_file = result.agent_path / "integration_test_agent_agent.py"
        assert agent_file.exists()
        
        skill_file = result.skill_path / "SKILL.md"
        assert skill_file.exists()
        
        # Verify content
        skill_content = skill_file.read_text()
        assert "integration-test-agent" in skill_content
        assert "Integration test agent" in skill_content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
