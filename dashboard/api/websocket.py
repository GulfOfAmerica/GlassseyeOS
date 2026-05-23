"""
WebSocket handlers for real-time metrics
"""

from flask_socketio import emit, join_room, leave_room
from typing import Dict, Any
import asyncio
import json


def setup_websocket_handlers(socketio, monitoring_system):
    """Setup WebSocket event handlers"""
    
    @socketio.on('connect')
    def handle_connect():
        """Handle client connection"""
        print('[WebSocket] Client connected')
        emit('connection_response', {'status': 'connected', 'message': 'Connected to Glasseye monitoring'})
    
    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client disconnection"""
        print('[WebSocket] Client disconnected')
    
    @socketio.on('subscribe_metrics')
    def handle_subscribe_metrics(data):
        """Subscribe to real-time metrics updates"""
        room = data.get('room', 'metrics')
        join_room(room)
        emit('subscription_response', {
            'status': 'subscribed',
            'room': room,
            'interval': 5
        })
        print(f'[WebSocket] Client subscribed to room: {room}')
    
    @socketio.on('unsubscribe_metrics')
    def handle_unsubscribe_metrics(data):
        """Unsubscribe from metrics updates"""
        room = data.get('room', 'metrics')
        leave_room(room)
        emit('subscription_response', {
            'status': 'unsubscribed',
            'room': room
        })
    
    @socketio.on('request_snapshot')
    def handle_request_snapshot():
        """Request current metrics snapshot"""
        try:
            health = monitoring_system.get_system_health()
            if health:
                emit('metrics_snapshot', {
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
            emit('error', {'message': str(e)})
    
    return socketio
