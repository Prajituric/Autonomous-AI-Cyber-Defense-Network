import logging
import json
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from ..core.utils import generate_id

logger = logging.getLogger(__name__)

class MemoryAgent(BaseAgent):
    """Agent that maintains semantic vector store of past incidents and agent decisions"""
    
    def __init__(self, redis_client=None, vector_store=None):
        super().__init__(name="MemoryAgent", redis_client=redis_client)
        self.vector_store = vector_store
        self.memory_cache = []  # Simple in-memory cache for demo purposes
        self.max_cache_size = 1000
        
    async def setup(self):
        """Setup agent"""
        await self.subscribe("defended_alerts")
        await self.subscribe("analyzed_alerts")
        await self.subscribe("memory:commands")
        await self.log("MemoryAgent setup complete", "info")
        
    async def process(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process an alert message for memory storage"""
        # Check if this is a command
        if "command" in message:
            return await self.process_command(message)
            
        # Store the alert in memory
        alert_id = message.get("id", generate_id())
        
        # Add to vector store
        await self.store_alert(message)
        
        # Log the storage
        await self.log(f"Stored alert {alert_id} in memory", "info")
        
        return {"status": "stored", "id": alert_id}
        
    async def process_command(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a command message"""
        command = message.get("command")
        
        if command == "status":
            return {
                "agent": self.name,
                "status": "running" if self.running else "stopped",
                "memory_count": len(self.memory_cache),
            }
        elif command == "query":
            query = message.get("query")
            limit = message.get("limit", 5)
            
            if query:
                results = await self.query_memory(query, limit)
                return {
                    "status": "success",
                    "query": query,
                    "results": results,
                }
            else:
                return {
                    "status": "error",
                    "message": "No query provided",
                }
        elif command == "clear":
            await self.clear_memory()
            return {
                "status": "success",
                "message": "Memory cleared",
            }
            
        return None
        
    async def store_alert(self, alert: Dict[str, Any]) -> None:
        """Store an alert in the vector store"""
        # In a real implementation, this would use a vector database like Chroma
        # For now, we'll use a simple in-memory cache
        
        # Create a memory entry
        memory_entry = {
            "id": alert.get("id", generate_id()),
            "timestamp": alert.get("timestamp", self.get_timestamp()),
            "attack_type": alert.get("attack_type", "unknown"),
            "source_ip": alert.get("source_ip", "unknown"),
            "target": alert.get("target", "unknown"),
            "severity": alert.get("severity", "medium"),
            "threat_score": alert.get("threat_score", 0.5),
            "analysis": alert.get("analysis", {}),
            "defense_actions": alert.get("defense_actions", []),
        }
        
        # Add to cache
        self.memory_cache.append(memory_entry)
        
        # Trim cache if needed
        if len(self.memory_cache) > self.max_cache_size:
            self.memory_cache = self.memory_cache[-self.max_cache_size:]
            
    async def query_memory(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Query the vector store for similar incidents"""
        # In a real implementation, this would use vector similarity search
        # For now, we'll use a simple keyword search
        
        results = []
        query_lower = query.lower()
        
        # Simple keyword matching
        for entry in reversed(self.memory_cache):  # Most recent first
            entry_text = json.dumps(entry).lower()
            if query_lower in entry_text:
                results.append(entry)
                if len(results) >= limit:
                    break
                    
        return results
        
    async def clear_memory(self) -> None:
        """Clear the memory cache"""
        self.memory_cache = []
        await self.log("Memory cache cleared", "warning")
        
    async def cleanup(self):
        """Cleanup resources"""
        await self.log("MemoryAgent stopped", "info")