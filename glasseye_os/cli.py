"""Command-line interface for Glasseye OS"""

import asyncio
import click
import json
from pathlib import Path

from glasseye_os.core.system import GlasseyeOS
from glasseye_os.core.config import GlasseyeConfig


@click.group()
@click.version_option(version="0.1.0")
def main() -> None:
    """Glasseye AI OS - Autonomous AI Security Research Operating System"""
    pass


@main.command()
@click.option("--config", type=click.Path(exists=True), help="Configuration file")
def start(config: str | None) -> None:
    """Start Glasseye OS"""
    click.echo("🔍 Starting Glasseye AI OS...")
    
    if config:
        glasseye_config = GlasseyeConfig.from_yaml(Path(config))
    else:
        glasseye_config = GlasseyeConfig.from_env()
    
    os_instance = GlasseyeOS(glasseye_config)
    
    try:
        asyncio.run(os_instance.run_forever())
    except KeyboardInterrupt:
        click.echo("\n👋 Glasseye OS shutting down...")


@main.command()
def status() -> None:
    """Get Glasseye OS status"""
    click.echo("📊 Glasseye OS Status")
    click.echo("Not implemented - requires running instance")


@main.command()
@click.option("--output", type=click.Path(), help="Output file for config")
def init(output: str | None) -> None:
    """Initialize Glasseye OS configuration"""
    click.echo("🚀 Initializing Glasseye OS configuration...")
    
    config = GlasseyeConfig()
    
    output_path = Path(output) if output else Path("config.yaml")
    config.to_yaml(output_path)
    
    click.echo(f"✅ Configuration saved to {output_path}")
    
    env_path = Path(".env")
    if not env_path.exists():
        env_path.write_text(Path(".env.example").read_text())
        click.echo(f"✅ Environment file created at {env_path}")


@main.command()
@click.argument("plugin_name")
def load_plugin(plugin_name: str) -> None:
    """Load a plugin"""
    click.echo(f"🔌 Loading plugin: {plugin_name}")
    click.echo("Not implemented - requires running instance")


@main.command()
def list_plugins() -> None:
    """List available plugins"""
    click.echo("📦 Available Plugins")
    click.echo("Not implemented - requires running instance")


@main.command()
@click.argument("agent_type")
@click.option("--name", help="Agent name")
def spawn_agent(agent_type: str, name: str | None) -> None:
    """Spawn a new agent"""
    click.echo(f"🤖 Spawning agent: {agent_type}")
    click.echo("Not implemented - requires running instance")


@main.command()
def health() -> None:
    """Check system health"""
    click.echo("🏥 System Health Check")
    
    async def check_health() -> None:
        config = GlasseyeConfig.from_env()
        os_instance = GlasseyeOS(config)
        await os_instance.health_monitor.start()
        
        health_report = os_instance.health_monitor.get_health_report()
        
        click.echo(json.dumps(health_report, indent=2))
        
        await os_instance.health_monitor.stop()
    
    asyncio.run(check_health())


@main.command()
def version() -> None:
    """Show version information"""
    click.echo("Glasseye AI OS v0.1.0")
    click.echo("Autonomous AI Security Research Operating System")


if __name__ == "__main__":
    main()
