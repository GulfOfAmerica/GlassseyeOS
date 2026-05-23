# Glasseye AI OS - Dynamic Agent Factory

## Overview

The **Dynamic Agent Factory** is a critical infrastructure component of Glasseye AI OS that enables **autonomous generation** of new security testing agents on-demand for emerging bug bounty targets.

Instead of manually coding each new agent, the Agent Factory provides:
- **Template-based agent generation** from 5 base templates
- **Automated skill/persona creation** with customizable capabilities
- **Built-in validation and quality assurance** at multiple strictness levels
- **Self-healing deployment** to the agents skill directory
- **Quick creation API** for rapid agent prototyping

## Architecture

### Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Agent Factory System                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐      ┌─────────────┐                      │
│  │ AgentFactory │◄─────┤ AgentSpec   │                      │
│  └──────┬───────┘      └─────────────┘                      │
│         │                                                     │
│         │ uses                                                │
│         ▼                                                     │
│  ┌──────────────┐      ┌─────────────────┐                  │
│  │ SkillBuilder │─────►│ Template System │                  │
│  └──────────────┘      └─────────────────┘                  │
│         │                                                     │
│         │ generates                                           │
│         ▼                                                     │
│  ┌──────────────────────────────────────┐                   │
│  │  Agent Files:                         │                   │
│  │  • Python class implementation        │                   │
│  │  • SKILL.md persona documentation     │                   │
│  │  • Test suite                         │                   │
│  │  • __init__.py package setup          │                   │
│  └──────────────────────────────────────┘                   │
│         │                                                     │
│         │ validated by                                        │
│         ▼                                                     │
│  ┌──────────────────────┐                                    │
│  │  ValidationReport    │                                    │
│  │  • Syntax checking   │                                    │
│  │  • Import validation │                                    │
│  │  • Test execution    │                                    │
│  └──────────────────────┘                                    │
│         │                                                     │
│         │ deployed as                                         │
│         ▼                                                     │
│  ┌──────────────────────┐                                    │
│  │  Deployed Agent      │                                    │
│  │  in ~/.agents/skills/│                                    │
│  └──────────────────────┘                                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Specification** → Define agent requirements via `AgentSpec`
2. **Generation** → `SkillBuilder` renders templates with spec data
3. **Validation** → Multi-level validation (minimal/standard/strict)
4. **Deployment** → Install to skills directory with SKILL.md persona

## Available Templates

The factory ships with **5 base templates** covering common security testing domains:

### 1. Security Tester Template
- **Domain**: General security testing and vulnerability scanning
- **Capabilities**: vulnerability-scan, security-assessment, penetration-testing
- **Use Cases**: Web app security, infrastructure testing, compliance checks

### 2. API Fuzzer Template
- **Domain**: REST/GraphQL API security testing
- **Capabilities**: api-fuzzing, authentication-testing, input-validation
- **Use Cases**: API endpoint testing, auth bypass, injection attacks

### 3. Contract Auditor Template
- **Domain**: Smart contract security auditing
- **Capabilities**: contract-audit, gas-optimization, upgrade-safety
- **Use Cases**: Solidity/Vyper audits, DeFi protocols, proxy contracts

### 4. OSINT Researcher Template
- **Domain**: Open source intelligence and reconnaissance
- **Capabilities**: osint-research, reconnaissance, attack-surface-mapping
- **Use Cases**: Target profiling, subdomain discovery, tech stack identification

### 5. Supply Chain Auditor Template
- **Domain**: Dependency and supply chain security
- **Capabilities**: dependency-audit, integrity-verification, typosquatting-detection
- **Use Cases**: NPM/PyPI audits, vulnerable dependencies, malicious packages

## Quick Start

### Creating Your First Agent

```python
from glasseye_os.core.agent_factory import quick_create_agent

# Create a GitHub Actions security scanner
result = await quick_create_agent(
    name="github-actions-scanner",
    description="Scans GitHub Actions workflows for security issues",
    template_type="security-tester",
    target_domain="github-actions",
    capabilities=[
        "workflow-analysis",
        "secret-detection",
        "permission-audit"
    ],
    trigger_phrases=[
        "scan GitHub Actions workflow",
        "audit GitHub Actions security",
        "check workflow for vulnerabilities",
        "analyze GitHub Actions permissions"
    ]
)

if result.success:
    print(f"✓ Agent deployed to: {result.skill_path}")
    print(f"Validation: {result.validation_report.summary()}")
else:
    print(f"✗ Deployment failed: {result.error_message}")
```

### Advanced Usage

```python
from glasseye_os.core.agent_factory import (
    AgentFactory,
    AgentSpec,
    TemplateType,
    ValidationLevel
)

# Initialize factory
factory = AgentFactory()

# Create detailed specification
spec = AgentSpec(
    name="aws-api-fuzzer",
    description="Fuzzes AWS API endpoints for security issues",
    template_type=TemplateType.API_FUZZER,
    target_domain="aws-api",
    capabilities=[
        "iam-policy-testing",
        "s3-bucket-fuzzing",
        "lambda-invocation-testing"
    ],
    trigger_phrases=[
        "fuzz AWS API",
        "test AWS permissions",
        "scan AWS endpoints",
        "audit AWS IAM"
    ],
    metadata={
        "author": "Security Team",
        "version": "1.0.0"
    }
)

# Create with strict validation
result = await factory.create_agent(
    spec,
    validation_level=ValidationLevel.STRICT,
    auto_deploy=True
)
```

## Validation Levels

The factory supports **3 validation levels**:

### Minimal Validation
- ✓ Agent file exists
- ✓ Python syntax is valid
- ✓ Basic structure checks

**Use when**: Rapid prototyping, experimental agents

### Standard Validation (Default)
- ✓ All minimal checks
- ✓ Import resolution
- ✓ Test suite exists
- ✓ Package structure valid

**Use when**: Normal development, production agents

### Strict Validation
- ✓ All standard checks
- ✓ Test suite execution (all tests must pass)
- ✓ Integration test validation
- ✓ Security audit checks

**Use when**: Critical agents, production deployments

## Directory Structure

Generated agents follow this structure:

```
/home/x/GlassseyeOS/
├── core/
│   └── agent_factory.py          # Main factory module
├── templates/
│   └── agents/
│       ├── security-tester-template/
│       │   ├── __init__.py
│       │   └── SKILL.md.template
│       ├── api-fuzzer-template/
│       ├── contract-auditor-template/
│       ├── osint-researcher-template/
│       └── supply-chain-auditor-template/
├── agents/
│   └── {agent-name}/            # Generated agent
│       ├── {agent_name}_agent.py
│       ├── __init__.py
│       └── tests/
│           └── test_{agent_name}_agent.py
└── tests/
    └── test_agent_factory.py     # Factory test suite
```

Deployed skills:

```
~/.agents/skills/
└── {agent-name}/                 # Deployed agent
    ├── SKILL.md                  # Persona documentation
    └── agent/                    # Agent implementation
        ├── {agent_name}_agent.py
        ├── __init__.py
        └── tests/
```

## CLI Usage

The factory includes a CLI for interactive usage:

```bash
# List available templates
python /home/x/GlassseyeOS/core/agent_factory.py list-templates

# Get template info
python /home/x/GlassseyeOS/core/agent_factory.py template-info security-tester
```

## Testing

Comprehensive test suite covers:

- AgentSpec validation
- SkillBuilder template rendering
- Agent class generation
- Validation system
- Deployment process
- Full integration workflows

Run tests:

```bash
cd /home/x/GlassseyeOS
pytest tests/test_agent_factory.py -v
```

## Best Practices

### Naming Conventions
- Use lowercase with hyphens: `github-actions-scanner`
- Be descriptive: `aws-lambda-security-auditor` not `aws-agent`
- Include target domain: `docker-container-scanner`

### Capabilities
- Start with high-level capabilities: `vulnerability-scan`
- Add specific sub-capabilities: `sql-injection-test`
- Use consistent naming: kebab-case

### Trigger Phrases
- Minimum 3 trigger phrases required
- Include action verbs: "scan", "audit", "analyze", "check"
- Cover different phrasings users might use
- Be specific to avoid conflicts with other agents

### Template Selection
- **Security Tester**: General web app/infrastructure security
- **API Fuzzer**: Specifically for API endpoints
- **Contract Auditor**: Smart contract/blockchain only
- **OSINT Researcher**: Reconnaissance and intelligence gathering
- **Supply Chain Auditor**: Dependencies and package security

## Real-World Examples

### Example 1: Jenkins Security Scanner

```python
result = await quick_create_agent(
    name="jenkins-security-scanner",
    description="Scans Jenkins instances for security misconfigurations",
    template_type="security-tester",
    target_domain="jenkins-ci",
    capabilities=[
        "credential-exposure-detection",
        "plugin-vulnerability-scan",
        "permission-audit"
    ],
    trigger_phrases=[
        "scan Jenkins for vulnerabilities",
        "audit Jenkins security",
        "check Jenkins plugins for CVEs",
        "analyze Jenkins permissions"
    ]
)
```

### Example 2: Stripe API Fuzzer

```python
result = await quick_create_agent(
    name="stripe-api-fuzzer",
    description="Fuzzes Stripe API for payment security issues",
    template_type="api-fuzzer",
    target_domain="stripe-api",
    capabilities=[
        "payment-intent-fuzzing",
        "webhook-validation-testing",
        "idempotency-key-testing"
    ],
    trigger_phrases=[
        "fuzz Stripe payment API",
        "test Stripe webhook security",
        "audit Stripe integration",
        "check Stripe idempotency"
    ]
)
```

### Example 3: UniswapV3 Contract Auditor

```python
result = await quick_create_agent(
    name="uniswapv3-auditor",
    description="Audits UniswapV3 fork contracts for vulnerabilities",
    template_type="contract-auditor",
    target_domain="uniswap-defi",
    capabilities=[
        "liquidity-pool-audit",
        "flash-loan-vulnerability-scan",
        "oracle-manipulation-check"
    ],
    trigger_phrases=[
        "audit UniswapV3 contract",
        "scan Uniswap pool for vulnerabilities",
        "check DEX contract security",
        "analyze flash loan risks"
    ]
)
```

## Extending the Factory

### Adding Custom Templates

1. Create template directory:
```bash
mkdir -p /home/x/GlassseyeOS/templates/agents/my-custom-template
```

2. Create `__init__.py` with base agent class
3. Create `SKILL.md.template` with placeholders
4. Template is now available for agent generation!

### Customizing Generated Code

The `SkillBuilder` class provides hooks for customization:

- `_generate_template_methods()`: Add template-specific methods
- `_format_capabilities_code()`: Customize capability definitions
- `_render_template()`: Control template rendering

## Troubleshooting

### Agent Creation Fails

**Symptom**: `DeploymentResult.success = False`

**Solutions**:
1. Check `error_message` in result
2. Verify agent name follows naming rules (lowercase, hyphens only)
3. Ensure at least 3 trigger phrases provided
4. Check template type is valid

### Validation Fails

**Symptom**: `ValidationReport.passed = False`

**Solutions**:
1. Review `validation_report.errors` list
2. Check Python syntax in generated code
3. Verify all imports can be resolved
4. Run with lower validation level for debugging

### Import Errors

**Symptom**: `ModuleNotFoundError` when using agent

**Solutions**:
1. Ensure GlassseyeOS is in PYTHONPATH
2. Check `__init__.py` files exist
3. Verify agent was deployed correctly
4. Re-create with `ValidationLevel.STANDARD`

## Future Enhancements

Planned features:
- LLM-powered capability generation
- Auto-discovery of agent requirements from bug bounty scope
- Agent performance metrics and optimization
- Template marketplace and sharing
- Visual agent builder UI
- Multi-language support (Go, Rust agents)

## Contributing

To contribute new templates or enhance the factory:

1. Create feature branch
2. Add tests to `test_agent_factory.py`
3. Update this documentation
4. Submit pull request

## License

MIT License - See LICENSE file

## Support

For issues or questions:
- GitHub Issues: [project-url]
- Documentation: This file
- Examples: See test suite

---

**Last Updated**: 2024
**Version**: 1.0.0
**Maintainer**: Glasseye AI OS Team
