# Glasseye AI OS Agent Factory - Quick Reference Card

## Quick Start (30 seconds)

```python
from glasseye_os.core.agent_factory import quick_create_agent

result = await quick_create_agent(
    name="my-agent",
    description="What the agent does",
    template_type="security-tester",  # or api-fuzzer, contract-auditor, osint-researcher, supply-chain-auditor
    target_domain="target-system",
    capabilities=["cap1", "cap2"],
    trigger_phrases=["phrase 1", "phrase 2", "phrase 3"]
)
```

## Templates

| Template | Use For |
|----------|---------|
| `security-tester` | General security testing, vulnerability scanning |
| `api-fuzzer` | REST/GraphQL API testing, auth testing |
| `contract-auditor` | Smart contract auditing, DeFi protocols |
| `osint-researcher` | Reconnaissance, intelligence gathering |
| `supply-chain-auditor` | Dependency scanning, package security |

## Validation Levels

| Level | Checks | Use When |
|-------|--------|----------|
| `MINIMAL` | Syntax, structure | Rapid prototyping |
| `STANDARD` | + imports, tests exist | Normal development |
| `STRICT` | + test execution | Production deployment |

## Advanced Usage

```python
from glasseye_os.core.agent_factory import (
    AgentFactory, AgentSpec, TemplateType, ValidationLevel
)

factory = AgentFactory()

spec = AgentSpec(
    name="my-specialized-agent",
    description="Detailed description",
    template_type=TemplateType.API_FUZZER,
    target_domain="aws-api",
    capabilities=["fuzzing", "auth-testing"],
    trigger_phrases=["test API", "fuzz endpoint", "scan API"]
)

result = await factory.create_agent(
    spec,
    validation_level=ValidationLevel.STRICT,
    auto_deploy=True
)
```

## CLI Commands

```bash
# List templates
python /home/x/GlassseyeOS/core/agent_factory.py list-templates

# Run tests
cd /home/x/GlassseyeOS
pytest tests/test_agent_factory.py -v
```

## Naming Rules

✅ **Good**: `github-actions-scanner`, `aws-s3-fuzzer`, `uniswap-auditor`  
❌ **Bad**: `GitHub_Scanner`, `aws scanner`, `test-agent-1`

Rules:
- Lowercase only
- Hyphens for spaces
- No underscores or special characters
- Descriptive, include target domain

## Minimum Requirements

- `name`: kebab-case string
- `description`: Clear, concise description
- `template_type`: One of 5 templates
- `target_domain`: What system/platform it targets
- `capabilities`: List of capability names
- `trigger_phrases`: At least 3 unique phrases

## Output Locations

- **Agents**: `/home/x/GlassseyeOS/agents/{agent_name}/`
- **Skills**: `/root/.agents/skills/{agent-name}/`
- **Tests**: `{agent_dir}/tests/test_{agent_name}_agent.py`

## Common Patterns

### Bug Bounty Scanner
```python
result = await quick_create_agent(
    name="platform-scanner",
    description="Scans Platform X for security issues",
    template_type="security-tester",
    target_domain="platform-x",
    capabilities=["vuln-scan", "config-audit"],
    trigger_phrases=["scan Platform X", "audit Platform X", "test Platform X"]
)
```

### API Tester
```python
result = await quick_create_agent(
    name="api-security-tester",
    description="Tests API endpoints for security flaws",
    template_type="api-fuzzer",
    target_domain="rest-api",
    capabilities=["endpoint-fuzzing", "auth-bypass"],
    trigger_phrases=["fuzz API", "test API auth", "scan endpoints"]
)
```

### Smart Contract Auditor
```python
result = await quick_create_agent(
    name="defi-auditor",
    description="Audits DeFi protocols for vulnerabilities",
    template_type="contract-auditor",
    target_domain="ethereum-defi",
    capabilities=["reentrancy-check", "flash-loan-audit"],
    trigger_phrases=["audit DeFi", "check contract", "scan protocol"]
)
```

## Troubleshooting

### Agent creation fails
- Check name follows kebab-case rules
- Ensure at least 3 trigger phrases
- Verify template_type is valid

### Validation fails
- Review `result.validation_report.errors`
- Try lower validation level for debugging
- Check Python syntax in generated code

### Import errors
- Ensure GlassseyeOS in PYTHONPATH
- Verify `__init__.py` files exist
- Re-create with ValidationLevel.STANDARD

## Next Steps After Creation

1. Review generated agent code
2. Customize `_execute_template_logic()` method
3. Add capability-specific handlers
4. Expand test suite
5. Update SKILL.md documentation
6. Deploy to production

## Documentation

- **Full Guide**: `/home/x/GlassseyeOS/docs/agent-factory.md`
- **Source Code**: `/home/x/GlassseyeOS/core/agent_factory.py`
- **Tests**: `/home/x/GlassseyeOS/tests/test_agent_factory.py`

---
**Version**: 1.0.0 | **License**: MIT | **Status**: Production Ready
