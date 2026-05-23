"""Event-driven messaging system"""

import asyncio
import json
from typing import Dict, Any, Optional, Callable, Awaitable, List
from datetime import datetime
from dataclasses import dataclass, field
from collections import defaultdict
import redis.asyncio as redis

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


@dataclass
class Message:
    """Message definition"""
    channel: str
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    message_id: Optional[str] = None
    sender: Optional[str] = None


MessageHandler = Callable[[Message], Awaitable[None]]


class MessageBus:
    """Redis-based pub/sub message bus"""
    
    def __init__(
        self,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        redis_db: int = 0,
        redis_password: Optional[str] = None,
    ):
        self.redis_host = redis_host
        self.redis_port = redis_port
        self.redis_db = redis_db
        self.redis_password = redis_password
        
        self._redis: Optional[redis.Redis] = None
        self._pubsub: Optional[redis.client.PubSub] = None
        self._subscribers: Dict[str, List[MessageHandler]] = defaultdict(list)
        self._running = False
        self._listener_task: Optional[asyncio.Task] = None
    
    async def connect(self) -> None:
        """Connect to Redis"""
        self._redis = await redis.Redis(
            host=self.redis_host,
            port=self.redis_port,
            db=self.redis_db,
            password=self.redis_password,
            decode_responses=True,
        )
        
        self._pubsub = self._redis.pubsub()
        
        logger.info(
            "Connected to Redis",
            host=self.redis_host,
            port=self.redis_port,
            db=self.redis_db,
        )
    
    async def disconnect(self) -> None:
        """Disconnect from Redis"""
        if self._pubsub:
            await self._pubsub.close()
        if self._redis:
            await self._redis.close()
        
        logger.info("Disconnected from Redis")
    
    async def start(self) -> None:
        """Start message bus"""
        if not self._redis:
            await self.connect()
        
        self._running = True
        self._listener_task = asyncio.create_task(self._message_listener())
        
        logger.info("Message bus started")
    
    async def stop(self) -> None:
        """Stop message bus"""
        self._running = False
        
        if self._listener_task:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
        
        await self.disconnect()
        
        logger.info("Message bus stopped")
    
    async def publish(
        self,
        channel: str,
        data: Dict[str, Any],
        sender: Optional[str] = None,
    ) -> None:
        """Publish message to channel"""
        if not self._redis:
            logger.error("Redis not connected")
            return
        
        message = Message(
            channel=channel,
            data=data,
            sender=sender,
        )
        
        payload = json.dumps({
            "channel": message.channel,
            "data": message.data,
            "timestamp": message.timestamp.isoformat(),
            "sender": message.sender,
        })
        
        await self._redis.publish(channel, payload)
        
        logger.debug(
            "Message published",
            channel=channel,
            sender=sender,
            data_keys=list(data.keys()),
        )
    
    async def subscribe(self, channel: str, handler: MessageHandler) -> None:
        """Subscribe to channel"""
        if not self._pubsub:
            logger.error("PubSub not initialized")
            return
        
        if channel not in self._subscribers:
            await self._pubsub.subscribe(channel)
            logger.info("Subscribed to channel", channel=channel)
        
        self._subscribers[channel].append(handler)
    
    async def unsubscribe(self, channel: str, handler: Optional[MessageHandler] = None) -> None:
        """Unsubscribe from channel"""
        if channel not in self._subscribers:
            return
        
        if handler:
            self._subscribers[channel].remove(handler)
            if not self._subscribers[channel]:
                await self._pubsub.unsubscribe(channel)
                del self._subscribers[channel]
                logger.info("Unsubscribed from channel", channel=channel)
        else:
            await self._pubsub.unsubscribe(channel)
            del self._subscribers[channel]
            logger.info("Unsubscribed from channel", channel=channel)
    
    async def _message_listener(self) -> None:
        """Listen for messages"""
        if not self._pubsub:
            return
        
        async for message in self._pubsub.listen():
            if not self._running:
                break
            
            if message["type"] != "message":
                continue
            
            try:
                payload = json.loads(message["data"])
                msg = Message(
                    channel=payload["channel"],
                    data=payload["data"],
                    timestamp=datetime.fromisoformat(payload["timestamp"]),
                    sender=payload.get("sender"),
                )
                
                await self._dispatch_message(msg)
                
            except Exception as e:
                logger.error(
                    "Message processing error",
                    error=str(e),
                    message=message,
                    exc_info=True,
                )
    
    async def _dispatch_message(self, message: Message) -> None:
        """Dispatch message to handlers"""
        handlers = self._subscribers.get(message.channel, [])
        
        for handler in handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(
                    "Message handler error",
                    channel=message.channel,
                    handler=handler.__name__,
                    error=str(e),
                    exc_info=True,
                )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get message bus statistics"""
        return {
            "connected": self._redis is not None,
            "running": self._running,
            "subscribed_channels": len(self._subscribers),
            "total_handlers": sum(len(handlers) for handlers in self._subscribers.values()),
        }
