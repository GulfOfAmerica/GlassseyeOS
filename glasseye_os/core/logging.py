"""Structured logging for Glasseye OS"""

import sys
import structlog
from pathlib import Path
from typing import Any, Optional
from datetime import datetime


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    json_format: bool = True,
) -> None:
    """Configure structured logging for the application"""
    
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]
    
    if json_format:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance"""
    return structlog.get_logger(name)


class AuditLogger:
    """Audit logging for security-critical operations"""
    
    def __init__(self, log_file: str = "data/logs/audit.log"):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.logger = get_logger("audit")
    
    def log_event(
        self,
        event_type: str,
        user: str,
        action: str,
        resource: str,
        status: str,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        """Log an audit event"""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "user": user,
            "action": action,
            "resource": resource,
            "status": status,
            "details": details or {},
        }
        
        self.logger.info("audit_event", **event)
        
        with open(self.log_file, "a") as f:
            f.write(f"{event}\n")
    
    def log_agent_action(
        self,
        agent_id: str,
        action: str,
        target: str,
        result: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        """Log agent actions"""
        self.log_event(
            event_type="agent_action",
            user=agent_id,
            action=action,
            resource=target,
            status=result,
            details=metadata,
        )
