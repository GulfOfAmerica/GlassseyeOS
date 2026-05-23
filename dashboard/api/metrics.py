"""
REST API endpoints for monitoring metrics
"""

from flask import Blueprint, jsonify, request
from typing import Dict, Any
import asyncio

from core.monitoring import MonitoringSystem, TimePeriod


api = Blueprint('api', __name__, url_prefix='/api')

monitoring_system: MonitoringSystem = None


def init_api(ms: MonitoringSystem) -> None:
    """Initialize API with monitoring system"""
    global monitoring_system
    monitoring_system = ms


@api.route('/health')
def health():
    """Health check endpoint"""
    if not monitoring_system:
        return jsonify({'status': 'initializing'}), 503
    
    health_report = monitoring_system.get_system_health()
    if health_report:
        return jsonify({
            'status': 'healthy',
            'timestamp': health_report.timestamp.isoformat()
        })
    return jsonify({'status': 'unavailable'}), 503


@api.route('/metrics')
def get_all_metrics():
    """Get all current metrics"""
    if not monitoring_system:
        return jsonify({'error': 'Monitoring system not initialized'}), 503
    
    health = monitoring_system.get_system_health()
    if not health:
        return jsonify({'error': 'No metrics available'}), 503
    
    return jsonify({
        'timestamp': health.timestamp.isoformat(),
        'system': {
            'cpu_percent': health.system_metrics.cpu_usage_percent,
            'memory_percent': health.system_metrics.memory_usage_percent,
            'disk_percent': health.system_metrics.disk_usage_percent
        },
        'agents': {
            agent_id: {
                'name': metrics.agent_name,
                'status': metrics.status.value,
                'tasks_completed': metrics.tasks_completed,
                'findings': metrics.findings_discovered
            }
            for agent_id, metrics in health.agent_metrics.items()
        },
        'bounty': {
            'total_findings': health.bounty_metrics.total_findings,
            'revenue': health.bounty_metrics.total_revenue
        }
    })


@api.route('/prometheus')
def prometheus_metrics():
    """Prometheus metrics endpoint"""
    if not monitoring_system or not monitoring_system.prometheus_exporter:
        return "# Monitoring not initialized\n", 503
    
    from prometheus_client import generate_latest
    return generate_latest(monitoring_system.prometheus_exporter.registry), 200, {
        'Content-Type': 'text/plain; charset=utf-8'
    }
