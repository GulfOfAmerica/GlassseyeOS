"""Example plugin for custom reporting"""

from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from glasseye_os.core.plugins import Plugin, PluginMetadata
from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


class ReportingPlugin(Plugin):
    """Plugin for generating security reports"""
    
    metadata = PluginMetadata(
        name="reporting",
        version="1.0.0",
        description="Generate security research reports",
        author="Glasseye Team",
        capabilities=["html_report", "markdown_report", "json_export"],
    )
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.output_dir = Path(self.config.get("output_dir", "reports"))
    
    async def initialize(self) -> None:
        """Initialize plugin"""
        await super().initialize()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Reporting plugin initialized", output_dir=str(self.output_dir))
    
    async def generate_report(
        self,
        title: str,
        findings: list[Dict[str, Any]],
        format: str = "markdown"
    ) -> Path:
        """Generate a security report"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp}.{format}"
        filepath = self.output_dir / filename
        
        if format == "markdown":
            content = self._generate_markdown(title, findings)
        else:
            import json
            content = json.dumps({"title": title, "findings": findings}, indent=2)
        
        filepath.write_text(content)
        logger.info("Report generated", title=title, filepath=str(filepath))
        
        return filepath
    
    def _generate_markdown(self, title: str, findings: list[Dict[str, Any]]) -> str:
        """Generate Markdown report"""
        lines = [f"# {title}", "", f"Generated: {datetime.utcnow().isoformat()}", "", "## Findings", ""]
        
        for i, finding in enumerate(findings, 1):
            lines.append(f"### {i}. {finding.get('title', 'Finding')}")
            lines.append(f"- **Severity**: {finding.get('severity', 'unknown')}")
            lines.append(f"- **Description**: {finding.get('description', 'N/A')}")
            lines.append("")
        
        return "\n".join(lines)
