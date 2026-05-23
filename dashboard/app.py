"""
Real-Time Monitoring Dashboard Web Application

Provides:
- Real-time metrics via WebSocket
- REST API endpoints
- Web UI with multiple views
- Historical data visualization
"""

from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.monitoring import (
    MonitoringSystem, TimePeriod, AlertSeverity,
    Alert, Event
)


app = Flask(__name__)
app.config['SECRET_KEY'] = 'glasseye-monitoring-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global monitoring system
monitoring_system: Optional[MonitoringSystem] = None


def get_monitoring_system() -> MonitoringSystem:
    """Get or create monitoring system"""
    global monitoring_system
    if monitoring_system is None:
        monitoring_system = MonitoringSystem()
        # Start in background
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(monitoring_system.start())
    return monitoring_system


@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')


@app.route('/agents')
def agents():
    """Agent status page"""
    return render_template('agents.html')


@app.route('/findings')
def findings():
    """Findings list page"""
    return render_template('findings.html')


@app.route('/revenue')
def revenue():
    """Revenue metrics page"""
    return render_template('revenue.html')


@app.route('/api/health')
def api_health():
    """Get system health status"""
    try:
        ms = get_monitoring_system()
        health = ms.get_system_health()
        
        if health:
            return jsonify({
                'status': 'ok',
                'overall_status': health.overall_status,
                'timestamp': health.timestamp.isoformat(),
                'system': {
                    'cpu_usage': health.system_metrics.cpu_usage_percent,
                    'memory_usage': health.system_metrics.memory_usage_percent,
                    'disk_usage': health.system_metrics.disk_usage_percent,
                    'processes': health.system_metrics.total_processes
                }
            })
        else:
            return jsonify({'status': 'initializing'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/metrics/system')
def api_system_metrics():
    """Get system metrics"""
    try:
        ms = get_monitoring_system()
        health = ms.get_system_health()
        
        if not health:
            return jsonify({'error': 'No metrics available'}), 503
        
        sm = health.system_metrics
        return jsonify({
            'timestamp': sm.timestamp.isoformat(),
            'cpu': {
                'usage_percent': sm.cpu_usage_percent,
                'count': sm.cpu_count
            },
            'memory': {
                'usage_percent': sm.memory_usage_percent,
                'total_gb': round(sm.memory_total_gb, 2),
                'available_gb': round(sm.memory_available_gb, 2)
            },
            'disk': {
                'usage_percent': sm.disk_usage_percent,
                'total_gb': round(sm.disk_total_gb, 2),
                'free_gb': round(sm.disk_free_gb, 2)
            },
            'network': {
                'bytes_sent': sm.network_bytes_sent,
                'bytes_recv': sm.network_bytes_recv
            },
            'processes': {
                'python': sm.python_processes,
                'total': sm.total_processes
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/metrics/agents')
def api_agent_metrics():
    """Get agent metrics"""
    try:
        ms = get_monitoring_system()
        agent_stats = ms.get_agent_stats()
        
        agents = []
        for agent_id, metrics in agent_stats.items():
            agents.append({
                'id': agent_id,
                'name': metrics.agent_name,
                'status': metrics.status.value,
                'uptime_seconds': metrics.uptime_seconds,
                'tasks_completed': metrics.tasks_completed,
                'tasks_failed': metrics.tasks_failed,
                'findings': metrics.findings_discovered,
                'cpu_usage': metrics.cpu_usage_percent,
                'memory_mb': metrics.memory_usage_mb,
                'error_count': metrics.error_count
            })
        
        return jsonify({'agents': agents})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/metrics/bounty')
def api_bounty_metrics():
    """Get bug bounty metrics"""
    try:
        ms = get_monitoring_system()
        health = ms.get_system_health()
        
        if not health:
            return jsonify({'error': 'No metrics available'}), 503
        
        bm = health.bounty_metrics
        return jsonify({
            'total_findings': bm.total_findings,
            'findings_by_severity': bm.findings_by_severity,
            'submissions': {
                'pending': bm.submissions_pending,
                'triaged': bm.submissions_triaged,
                'accepted': bm.submissions_accepted,
                'rejected': bm.submissions_rejected,
                'duplicate': bm.submissions_duplicate
            },
            'revenue': {
                'total': bm.total_revenue,
                'by_month': bm.revenue_by_month,
                'by_target': bm.revenue_by_target,
                'by_agent': bm.revenue_by_agent
            },
            'acceptance_rate': bm.acceptance_rate,
            'avg_time_to_discovery_hours': bm.avg_time_to_discovery_hours
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/alerts')
def api_alerts():
    """Get active alerts"""
    try:
        ms = get_monitoring_system()
        health = ms.get_system_health()
        
        if not health:
            return jsonify({'alerts': []})
        
        alerts = []
        for alert in health.active_alerts:
            alerts.append({
                'id': alert.id,
                'severity': alert.severity.value,
                'component': alert.component,
                'message': alert.message,
                'timestamp': alert.timestamp.isoformat(),
                'acknowledged': alert.acknowledged,
                'resolved': alert.resolved,
                'metadata': alert.metadata
            })
        
        return jsonify({'alerts': alerts})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/revenue/<period>')
def api_revenue_report(period: str):
    """Get revenue report for period"""
    try:
        ms = get_monitoring_system()
        
        period_enum = TimePeriod(period)
        loop = asyncio.new_event_loop()
        report = loop.run_until_complete(ms.get_revenue_report(period_enum))
        
        return jsonify(report)
    except ValueError:
        return jsonify({'error': 'Invalid period'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@socketio.on('connect')
def handle_connect():
    """Handle WebSocket connection"""
    print(f'[WebSocket] Client connected')
    emit('connection_response', {'status': 'connected'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle WebSocket disconnection"""
    print(f'[WebSocket] Client disconnected')


@socketio.on('subscribe_metrics')
def handle_subscribe_metrics(data):
    """Subscribe to real-time metrics"""
    print(f'[WebSocket] Client subscribed to metrics')
    emit('subscription_response', {'status': 'subscribed', 'interval': 5})


def emit_metrics_update():
    """Emit metrics update to all connected clients"""
    try:
        ms = get_monitoring_system()
        health = ms.get_system_health()
        
        if health:
            socketio.emit('metrics_update', {
                'timestamp': health.timestamp.isoformat(),
                'system': {
                    'cpu': health.system_metrics.cpu_usage_percent,
                    'memory': health.system_metrics.memory_usage_percent,
                    'disk': health.system_metrics.disk_usage_percent
                },
                'agents': len(health.agent_metrics),
                'findings': health.bounty_metrics.total_findings,
                'revenue': health.bounty_metrics.total_revenue
            })
    except Exception as e:
        print(f'[WebSocket] Error emitting metrics: {e}')


def start_background_tasks():
    """Start background tasks for WebSocket updates"""
    import threading
    import time
    
    def metrics_broadcast():
        while True:
            emit_metrics_update()
            time.sleep(5)
    
    thread = threading.Thread(target=metrics_broadcast, daemon=True)
    thread.start()


if __name__ == '__main__':
    # Start background tasks
    start_background_tasks()
    
    # Run the app
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
