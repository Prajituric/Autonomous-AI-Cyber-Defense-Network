import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import redis.asyncio as redis
from ..core.config import settings
from ..core.utils import format_log_entry, generate_id

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """Base class for all agents in the Neural Fortress system"""
    
    def __init__(self, name: str, redis_client: Optional[redis.Redis] = None):
        self.name = name
        self.id = generate_id()
        self.redis = redis_client or redis.from_url(settings.REDIS_URL)
        self.running = False
        self.subscribed_channels = []
        
    async def start(self):
        """Start the agent"""
        if self.running:
            logger.warning(f"Agent {self.name} is already running")
            return
            
        self.running = True
        logger.info(f"Starting agent: {self.name}")
        await self.setup()
        
        # Start the main processing loop
        asyncio.create_task(self.run_loop())
        
    async def stop(self):
        """Stop the agent"""
        if not self.running:
            logger.warning(f"Agent {self.name} is not running")
            return
            
        self.running = False
        logger.info(f"Stopping agent: {self.name}")
        await self.cleanup()
        
    @abstractmethod
    async def setup(self):
        """Setup agent (override in subclass)"""
        pass
        
    @abstractmethod
    async def process(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a message (override in subclass)"""
        pass
        
    @abstractmethod
    async def cleanup(self):
        """Cleanup resources (override in subclass)"""
        pass
        
    async def run_loop(self):
        """Main processing loop"""
        try:
            while self.running:
                # Process messages from subscribed channels
                for channel in self.subscribed_channels:
                    message = await self.receive_message(channel)
                    if message:
                        result = await self.process(message)
                        if result:
                            await self.publish_message(f"{self.name}:output", result)
                
                # Sleep to avoid CPU overuse
                await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Error in agent {self.name} run loop: {e}")
            self.running = False
            
    async def subscribe(self, channel: str):
        """Subscribe to a Redis channel"""
        if channel not in self.subscribed_channels:
            self.subscribed_channels.append(channel)
            logger.info(f"Agent {self.name} subscribed to channel: {channel}")
            
    async def unsubscribe(self, channel: str):
        """Unsubscribe from a Redis channel"""
        if channel in self.subscribed_channels:
            self.subscribed_channels.remove(channel)
            logger.info(f"Agent {self.name} unsubscribed from channel: {channel}")
            
    async def publish_message(self, channel: str, message: Dict[str, Any]):
        """Publish a message to a Redis channel"""
        import json
        await self.redis.publish(channel, json.dumps(message))
        
    async def receive_message(self, channel: str) -> Optional[Dict[str, Any]]:
        """Receive a message from a Redis channel (non-blocking)"""
        import json
        message = await self.redis.lpop(channel)
        if message:
            try:
                return json.loads(message)
            except json.JSONDecodeError:
                logger.error(f"Failed to parse message from channel {channel}")
        return None
        
    async def log(self, message: str, severity: str = "info", metadata: Optional[Dict[str, Any]] = None):
        """Log a message"""
        log_entry = format_log_entry(
            log_type="agent",
            message=message,
            source=self.name,
            severity=severity,
            metadata=metadata or {},
        )
        await self.publish_message("logs", log_entry)
        logger.info(f"[{self.name}] {message}")