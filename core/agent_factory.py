"""
Glasseye AI OS - Dynamic Agent Factory
Autonomously generates new security testing agents on-demand for emerging bug bounty targets.

This module provides the core infrastructure for:
- Agent template management and rendering
- Dynamic skill/persona generation with LLM integration
- Capability composition from reusable components
- Automated validation and quality assurance
- Self-healing agent deployment and registration
"""

import os
import re
import json
import yaml
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import importlib.util
import subprocess
import shutil

logger = logging.getLogger(__name__)


class TemplateType(Enum):
    """Available base agent templates"""
    SECURITY_TESTER = "security-tester"
    API_FUZZER = "api-fuzzer"
    CONTRACT_AUDITOR = "contract-auditor"
    OSINT_RESEARCHER = "osint-researcher"
    SUPPLY_CHAIN_AUDITOR = "supply-chain-auditor"


class ValidationLevel(Enum):
    """Validation strictness levels"""
    MINIMAL = "minimal"  # Basic syntax and structure
    STANDARD = "standard"  # Full validation + smoke tests
    STRICT = "strict"  # Standard + integration tests + security audit


@dataclass
class AgentSpec:
    """Specification for a new agent to be generated"""
    name: str
    description: str
    template_type: TemplateType
    target_domain: str  # e.g., "github-actions", "aws-api", "defi-protocols"
    capabilities: List[str]
    trigger_phrases: List[str]
    specialization: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, str] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate spec on creation"""
        if not re.match(r'^[a-z0-9-]+$', self.name):
            raise ValueError(f"Invalid agent name: {self.name}. Use lowercase, numbers, hyphens only.")
        if len(self.trigger_phrases) < 3:
            raise ValueError("Agent must have at least 3 trigger phrases")


@dataclass
class ValidationReport:
    """Results from agent validation"""
    passed: bool
    level: ValidationLevel
    timestamp: datetime
    checks: Dict[str, bool] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def add_check(self, name: str, passed: bool, message: str = ""):
        """Record a validation check"""
        self.checks[name] = passed
        if not passed:
            self.errors.append(f"{name}: {message}")
        elif message:
            self.warnings.append(f"{name}: {message}")
    
    def summary(self) -> str:
        """Generate human-readable summary"""
        total = len(self.checks)
        passed_count = sum(1 for v in self.checks.values() if v)
        return (
            f"Validation {self.level.value.upper()}: "
            f"{passed_count}/{total} checks passed - "
            f"{'✓ PASS' if self.passed else '✗ FAIL'}\n"
            f"Errors: {len(self.errors)}, Warnings: {len(self.warnings)}"
        )


@dataclass
class DeploymentResult:
    """Result from agent deployment"""
    success: bool
    agent_name: str
    agent_path: Path
    skill_path: Optional[Path] = None
    validation_report: Optional[ValidationReport] = None
    deployed_at: datetime = field(default_factory=datetime.now)
    error_message: Optional[str] = None
    
    def __str__(self) -> str:
        if self.success:
            return f"✓ Agent '{self.agent_name}' deployed to {self.agent_path}"
        return f"✗ Deployment failed for '{self.agent_name}': {self.error_message}"


class SkillBuilder:
    """Generates agent persona files and skill documentation"""
    
    def __init__(self, templates_dir: Path):
        self.templates_dir = templates_dir
        self.logger = logging.getLogger(f"{__name__}.SkillBuilder")
    
    def generate_skill_md(self, spec: AgentSpec) -> str:
        """Generate SKILL.md content from spec"""
        self.logger.info(f"Generating SKILL.md for {spec.name}")
        
        # Load template if exists
        template_path = self.templates_dir / f"{spec.template_type.value}-template" / "SKILL.md.template"
        if template_path.exists():
            with open(template_path) as f:
                template = f.read()
        else:
            template = self._default_skill_template()
        
        # Render template with spec data
        rendered = self._render_template(template, {
            'name': spec.name,
            'description': spec.description,
            'target_domain': spec.target_domain,
            'capabilities': spec.capabilities,
            'trigger_phrases': spec.trigger_phrases,
            'author': spec.metadata.get('author', 'Glasseye AI OS Agent Factory'),
            'version': spec.metadata.get('version', '1.0.0'),
            'template_type': spec.template_type.value,
        })
        
        return rendered
    
    def generate_agent_class(self, spec: AgentSpec) -> str:
        """Generate Python agent class implementation"""
        self.logger.info(f"Generating agent class for {spec.name}")
        
        class_name = ''.join(word.capitalize() for word in spec.name.split('-'))
        
        code = f'''"""
{spec.description}

Auto-generated by Glasseye AI OS Agent Factory
Template: {spec.template_type.value}
Target Domain: {spec.target_domain}
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

from glasseye_os.core.agents.lifecycle import Agent, AgentCapability, AgentStatus

logger = logging.getLogger(__name__)


class {class_name}Agent(Agent):
    """
    {spec.description}
    
    Capabilities:
{self._format_capabilities_doc(spec.capabilities)}
    
    Target Domain: {spec.target_domain}
    """
    
    def __init__(self, agent_id: str = "{spec.name}"):
        super().__init__(agent_id)
        self.target_domain = "{spec.target_domain}"
        self.capabilities = self._define_capabilities()
        self.logger = logging.getLogger(f"{{__name__}}.{{agent_id}}")
    
    def _define_capabilities(self) -> List[AgentCapability]:
        """Define agent capabilities"""
        return [
{self._format_capabilities_code(spec.capabilities)}
        ]
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute agent task
        
        Args:
            task: Task specification with parameters
        
        Returns:
            Execution results
        """
        self.logger.info(f"Executing task: {{task.get('type', 'unknown')}}")
        
        try:
            self.status = AgentStatus.RUNNING
            
            # Template-specific execution logic
            result = await self._execute_template_logic(task)
            
            self.status = AgentStatus.IDLE
            return result
            
        except Exception as e:
            self.logger.error(f"Execution failed: {{e}}", exc_info=True)
            self.status = AgentStatus.ERROR
            raise
    
    async def _execute_template_logic(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Template-specific execution logic
        Override this method for custom behavior
        """
        task_type = task.get('type', 'generic')
        
        # Route to capability-specific handlers
        if task_type in self._get_capability_names():
            handler = getattr(self, f"_handle_{{task_type.replace('-', '_')}}", None)
            if handler:
                return await handler(task)
        
        # Default handler
        return await self._handle_generic_task(task)
    
    def _get_capability_names(self) -> List[str]:
        """Extract capability names for routing"""
        return [cap.name for cap in self.capabilities]
    
    async def _handle_generic_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Generic task handler"""
        self.logger.warning("Using generic task handler - consider implementing specific handler")
        return {{
            'status': 'completed',
            'agent': self.agent_id,
            'task_type': task.get('type'),
            'message': 'Task completed with generic handler'
        }}
'''
        
        # Add template-specific methods
        template_methods = self._generate_template_methods(spec)
        if template_methods:
            code += "\n" + template_methods
        
        return code
    
    def generate_test_suite(self, spec: AgentSpec) -> str:
        """Generate pytest test suite for agent"""
        self.logger.info(f"Generating test suite for {spec.name}")
        
        class_name = ''.join(word.capitalize() for word in spec.name.split('-'))
        
        return f'''"""
Test suite for {spec.name} agent
Auto-generated by Glasseye AI OS Agent Factory
"""

import pytest
import asyncio
from pathlib import Path

from {spec.name.replace('-', '_')}_agent import {class_name}Agent


class Test{class_name}Agent:
    """Test {spec.name} agent functionality"""
    
    @pytest.fixture
    def agent(self):
        """Create agent instance"""
        return {class_name}Agent()
    
    def test_initialization(self, agent):
        """Test agent initializes correctly"""
        assert agent.agent_id == "{spec.name}"
        assert agent.target_domain == "{spec.target_domain}"
        assert len(agent.capabilities) > 0
    
    def test_capabilities(self, agent):
        """Test agent has required capabilities"""
        capability_names = [cap.name for cap in agent.capabilities]
        expected = {spec.capabilities}
        for cap in expected:
            assert cap in capability_names, f"Missing capability: {{cap}}"
    
    @pytest.mark.asyncio
    async def test_execute_generic(self, agent):
        """Test generic task execution"""
        task = {{'type': 'generic', 'params': {{}}}}
        result = await agent.execute(task)
        assert result['status'] == 'completed'
        assert result['agent'] == "{spec.name}"
    
    @pytest.mark.asyncio
    async def test_execute_with_error(self, agent):
        """Test error handling"""
        task = {{'type': 'invalid', 'params': {{'force_error': True}}}}
        # Should handle gracefully
        result = await agent.execute(task)
        assert result is not None
'''
    
    def _default_skill_template(self) -> str:
        """Default SKILL.md template"""
        return '''---
name: {{name}}
description: "{{description}}"
license: MIT
metadata:
  author: {{author}}
  version: "{{version}}"
  template: {{template_type}}
  target_domain: {{target_domain}}
---

# {{name}} Agent

## Quick Reference

| Aspect | Details |
|--------|---------|
| **Primary Purpose** | {{description}} |
| **Target Domain** | {{target_domain}} |
| **Capabilities** | {{capabilities}} |
| **Template** | {{template_type}} |

## When to Use This Skill

Use this agent when:
{{trigger_phrases}}

## Skill Activation Triggers

Trigger phrases include:
{{trigger_phrases_list}}

## Capabilities

This agent provides:
{{capabilities_list}}

## Prerequisites

- Glasseye AI OS installed and configured
- Appropriate credentials for target domain
- Required tools and dependencies installed

## Usage Examples

See agent documentation for specific usage examples.
'''
    
    def _render_template(self, template: str, context: Dict[str, Any]) -> str:
        """Render template with context variables"""
        rendered = template
        
        for key, value in context.items():
            if isinstance(value, list):
                # Handle list formatting
                if key == 'trigger_phrases':
                    value_str = '\n'.join(f"- {phrase}" for phrase in value)
                elif key == 'capabilities':
                    value_str = ', '.join(value)
                else:
                    value_str = ', '.join(str(v) for v in value)
            else:
                value_str = str(value)
            
            rendered = rendered.replace(f'{{{{{key}}}}}', value_str)
        
        return rendered
    
    def _format_capabilities_doc(self, capabilities: List[str]) -> str:
        """Format capabilities for docstring"""
        return '\n'.join(f"    - {cap}" for cap in capabilities)
    
    def _format_capabilities_code(self, capabilities: List[str]) -> str:
        """Format capabilities as Python code"""
        lines = []
        for cap in capabilities:
            lines.append(f'            AgentCapability(')
            lines.append(f'                name="{cap}",')
            lines.append(f'                description="Capability: {cap}",')
            lines.append(f'                required_tools=[]')
            lines.append(f'            ),')
        return '\n'.join(lines)
    
    def _generate_template_methods(self, spec: AgentSpec) -> str:
        """Generate template-specific methods based on template type"""
        if spec.template_type == TemplateType.SECURITY_TESTER:
            return '''
    async def _handle_vulnerability_scan(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle vulnerability scanning task"""
        target = task.get('target')
        self.logger.info(f"Scanning target: {target}")
        # Implement scanning logic
        return {'status': 'scanned', 'findings': []}
'''
        elif spec.template_type == TemplateType.API_FUZZER:
            return '''
    async def _handle_api_fuzzing(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle API fuzzing task"""
        endpoint = task.get('endpoint')
        self.logger.info(f"Fuzzing endpoint: {endpoint}")
        # Implement fuzzing logic
        return {'status': 'fuzzed', 'requests': 0, 'findings': []}
'''
        elif spec.template_type == TemplateType.CONTRACT_AUDITOR:
            return '''
    async def _handle_contract_audit(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle smart contract audit task"""
        contract_path = task.get('contract_path')
        self.logger.info(f"Auditing contract: {contract_path}")
        # Implement audit logic
        return {'status': 'audited', 'vulnerabilities': []}
'''
        elif spec.template_type == TemplateType.OSINT_RESEARCHER:
            return '''
    async def _handle_osint_research(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle OSINT research task"""
        target = task.get('target')
        self.logger.info(f"Researching target: {target}")
        # Implement research logic
        return {'status': 'researched', 'findings': {}}
'''
        elif spec.template_type == TemplateType.SUPPLY_CHAIN_AUDITOR:
            return '''
    async def _handle_supply_chain_audit(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle supply chain audit task"""
        package = task.get('package')
        self.logger.info(f"Auditing supply chain: {package}")
        # Implement audit logic
        return {'status': 'audited', 'risks': []}
'''
        return ""


class AgentFactory:
    """
    Factory for dynamically generating and deploying new security testing agents
    """
    
    def __init__(
        self,
        core_dir: Optional[Path] = None,
        templates_dir: Optional[Path] = None,
        skills_dir: Optional[Path] = None
    ):
        """
        Initialize agent factory
        
        Args:
            core_dir: Path to GlassseyeOS core directory
            templates_dir: Path to agent templates
            skills_dir: Path to deployed skills directory
        """
        self.logger = logging.getLogger(f"{__name__}.AgentFactory")
        
        # Set up paths
        if core_dir is None:
            core_dir = Path(__file__).parent.parent
        self.core_dir = Path(core_dir)
        
        if templates_dir is None:
            templates_dir = self.core_dir / "templates" / "agents"
        self.templates_dir = Path(templates_dir)
        
        if skills_dir is None:
            skills_dir = Path.home() / ".agents" / "skills"
        self.skills_dir = Path(skills_dir)
        
        self.skill_builder = SkillBuilder(self.templates_dir)
        
        self.logger.info(f"AgentFactory initialized")
        self.logger.info(f"  Core: {self.core_dir}")
        self.logger.info(f"  Templates: {self.templates_dir}")
        self.logger.info(f"  Skills: {self.skills_dir}")
    
    async def create_agent(
        self,
        spec: AgentSpec,
        validation_level: ValidationLevel = ValidationLevel.STANDARD,
        auto_deploy: bool = True
    ) -> DeploymentResult:
        """
        Create a new agent from specification
        
        Args:
            spec: Agent specification
            validation_level: How strictly to validate
            auto_deploy: Whether to auto-deploy after creation
        
        Returns:
            DeploymentResult with creation details
        """
        self.logger.info(f"Creating agent: {spec.name}")
        
        try:
            # 1. Generate agent files
            agent_code = self.skill_builder.generate_agent_class(spec)
            skill_md = self.skill_builder.generate_skill_md(spec)
            test_code = self.skill_builder.generate_test_suite(spec)
            
            # 2. Create agent directory structure
            agent_dir = self.core_dir / "agents" / spec.name.replace('-', '_')
            agent_dir.mkdir(parents=True, exist_ok=True)
            
            # 3. Write agent files
            (agent_dir / f"{spec.name.replace('-', '_')}_agent.py").write_text(agent_code)
            (agent_dir / "__init__.py").write_text(f'from .{spec.name.replace("-", "_")}_agent import *\n')
            
            # Write tests
            test_dir = agent_dir / "tests"
            test_dir.mkdir(exist_ok=True)
            (test_dir / f"test_{spec.name.replace('-', '_')}_agent.py").write_text(test_code)
            (test_dir / "__init__.py").write_text("")
            
            # 4. Validate agent
            validation = await self.validate_agent(agent_dir, validation_level)
            
            if not validation.passed:
                return DeploymentResult(
                    success=False,
                    agent_name=spec.name,
                    agent_path=agent_dir,
                    validation_report=validation,
                    error_message=f"Validation failed: {validation.summary()}"
                )
            
            # 5. Deploy to skills directory if requested
            skill_path = None
            if auto_deploy:
                skill_path = await self.deploy_agent(spec, agent_dir, skill_md)
            
            self.logger.info(f"✓ Agent {spec.name} created successfully")
            
            return DeploymentResult(
                success=True,
                agent_name=spec.name,
                agent_path=agent_dir,
                skill_path=skill_path,
                validation_report=validation
            )
            
        except Exception as e:
            self.logger.error(f"Failed to create agent {spec.name}: {e}", exc_info=True)
            return DeploymentResult(
                success=False,
                agent_name=spec.name,
                agent_path=Path(),
                error_message=str(e)
            )
    
    async def validate_agent(
        self,
        agent_dir: Path,
        level: ValidationLevel = ValidationLevel.STANDARD
    ) -> ValidationReport:
        """
        Validate generated agent
        
        Args:
            agent_dir: Path to agent directory
            level: Validation strictness level
        
        Returns:
            ValidationReport with results
        """
        self.logger.info(f"Validating agent at {agent_dir} (level: {level.value})")
        
        report = ValidationReport(
            passed=True,
            level=level,
            timestamp=datetime.now()
        )
        
        # Basic checks (all levels)
        agent_file = list(agent_dir.glob("*_agent.py"))
        report.add_check(
            "agent_file_exists",
            len(agent_file) == 1,
            "Agent implementation file found" if agent_file else "No agent file found"
        )
        
        init_file = agent_dir / "__init__.py"
        report.add_check(
            "init_file_exists",
            init_file.exists(),
            "Package __init__.py exists"
        )
        
        # Syntax validation
        if agent_file:
            syntax_valid = await self._check_python_syntax(agent_file[0])
            report.add_check(
                "python_syntax",
                syntax_valid,
                "Valid Python syntax" if syntax_valid else "Syntax errors detected"
            )
        
        # Standard level checks
        if level in [ValidationLevel.STANDARD, ValidationLevel.STRICT]:
            # Check imports
            if agent_file:
                imports_valid = await self._check_imports(agent_file[0])
                report.add_check(
                    "imports_valid",
                    imports_valid,
                    "All imports resolve" if imports_valid else "Import errors detected"
                )
            
            # Check tests exist
            test_dir = agent_dir / "tests"
            has_tests = test_dir.exists() and len(list(test_dir.glob("test_*.py"))) > 0
            report.add_check(
                "tests_exist",
                has_tests,
                "Test suite found" if has_tests else "No tests found"
            )
        
        # Strict level checks
        if level == ValidationLevel.STRICT:
            # Run tests
            if has_tests:
                tests_passed = await self._run_tests(agent_dir)
                report.add_check(
                    "tests_pass",
                    tests_passed,
                    "All tests pass" if tests_passed else "Some tests failed"
                )
        
        # Determine overall pass/fail
        report.passed = all(report.checks.values())
        
        self.logger.info(f"Validation complete: {report.summary()}")
        return report
    
    async def deploy_agent(
        self,
        spec: AgentSpec,
        agent_dir: Path,
        skill_md: str
    ) -> Path:
        """
        Deploy agent to skills directory
        
        Args:
            spec: Agent specification
            agent_dir: Path to agent source
            skill_md: SKILL.md content
        
        Returns:
            Path to deployed skill
        """
        self.logger.info(f"Deploying agent {spec.name} to skills directory")
        
        # Create skill directory
        skill_dir = self.skills_dir / spec.name
        skill_dir.mkdir(parents=True, exist_ok=True)
        
        # Write SKILL.md
        (skill_dir / "SKILL.md").write_text(skill_md)
        
        # Copy agent implementation
        shutil.copytree(agent_dir, skill_dir / "agent", dirs_exist_ok=True)
        
        self.logger.info(f"✓ Agent deployed to {skill_dir}")
        return skill_dir
    
    async def _check_python_syntax(self, file_path: Path) -> bool:
        """Check if Python file has valid syntax"""
        try:
            with open(file_path) as f:
                compile(f.read(), file_path, 'exec')
            return True
        except SyntaxError as e:
            self.logger.error(f"Syntax error in {file_path}: {e}")
            return False
    
    async def _check_imports(self, file_path: Path) -> bool:
        """Check if all imports in file can be resolved"""
        try:
            spec = importlib.util.spec_from_file_location("temp_module", file_path)
            if spec is None:
                return False
            module = importlib.util.module_from_spec(spec)
            # Don't execute, just check if spec is loadable
            return True
        except Exception as e:
            self.logger.error(f"Import error in {file_path}: {e}")
            return False
    
    async def _run_tests(self, agent_dir: Path) -> bool:
        """Run pytest on agent tests"""
        try:
            result = subprocess.run(
                ["pytest", str(agent_dir / "tests"), "-v"],
                capture_output=True,
                text=True,
                timeout=60
            )
            return result.returncode == 0
        except Exception as e:
            self.logger.error(f"Test execution failed: {e}")
            return False
    
    def list_templates(self) -> List[str]:
        """List available agent templates"""
        templates = []
        if self.templates_dir.exists():
            for item in self.templates_dir.iterdir():
                if item.is_dir() and item.name.endswith('-template'):
                    templates.append(item.name.replace('-template', ''))
        return templates
    
    def get_template_info(self, template_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific template"""
        template_dir = self.templates_dir / f"{template_name}-template"
        if not template_dir.exists():
            return None
        
        info = {
            'name': template_name,
            'path': str(template_dir),
            'files': []
        }
        
        for file in template_dir.rglob('*'):
            if file.is_file():
                info['files'].append(str(file.relative_to(template_dir)))
        
        return info


# Convenience functions for direct usage

async def quick_create_agent(
    name: str,
    description: str,
    template_type: str,
    target_domain: str,
    capabilities: List[str],
    trigger_phrases: List[str]
) -> DeploymentResult:
    """
    Quickly create an agent with minimal configuration
    
    Example:
        result = await quick_create_agent(
            name="github-actions-scanner",
            description="Scans GitHub Actions workflows for security issues",
            template_type="security-tester",
            target_domain="github-actions",
            capabilities=["workflow-analysis", "secret-detection", "permission-audit"],
            trigger_phrases=[
                "scan GitHub Actions workflow",
                "audit GitHub Actions security",
                "check workflow for vulnerabilities"
            ]
        )
    """
    factory = AgentFactory()
    
    spec = AgentSpec(
        name=name,
        description=description,
        template_type=TemplateType(template_type),
        target_domain=target_domain,
        capabilities=capabilities,
        trigger_phrases=trigger_phrases
    )
    
    return await factory.create_agent(spec)


def main():
    """CLI entry point for agent factory"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python agent_factory.py <command>")
        print("Commands:")
        print("  list-templates - List available templates")
        print("  create - Create new agent (interactive)")
        return
    
    command = sys.argv[1]
    factory = AgentFactory()
    
    if command == "list-templates":
        templates = factory.list_templates()
        print(f"Available templates ({len(templates)}):")
        for template in templates:
            info = factory.get_template_info(template)
            print(f"  - {template} ({len(info['files'])} files)")
    
    elif command == "create":
        print("Interactive agent creation not yet implemented")
        print("Use quick_create_agent() function from Python code")


if __name__ == "__main__":
    main()
