import logging
import json
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent
from ..core.utils import generate_id

logger = logging.getLogger(__name__)

class DefenseAgent(BaseAgent):
    """Agent that runs safe SOAR actions (block IP, disable user, isolate host) as dry-runs"""
    
    def __init__(self, redis_client=None):
        super().__init__(name="DefenseAgent", redis_client=redis_client)
        self.allowed_actions = ["block_ip", "disable_user", "isolate_host", "reset_password"]
        self.action_history = []
        
    async def setup(self):
        """Setup agent"""
        await self.subscribe("analyzed_alerts")
        await self.subscribe("defense:commands")
        await self.log("DefenseAgent setup complete", "info")
        
    async def process(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process an analyzed alert message"""
        # Check if this is a command
        if "command" in message:
            return await self.process_command(message)
            
        # Process alert for defense actions
        alert_id = message.get("id", generate_id())
        
        # Check if alert requires action
        if message.get("requires_escalation", False) and message.get("threat_score", 0) > 0.7:
            # Determine appropriate actions
            actions = await self.determine_actions(message)
            
            # Execute actions (dry-run)
            results = await self.execute_actions(actions, dry_run=True)
            
            # Add results to the alert
            message["defense_actions"] = results
            
            # Publish the defended alert
            await self.publish_message("defended_alerts", message)
            await self.log(f"Executed defense actions for alert {alert_id}", "warning")
        
        return message
        
    async def process_command(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a command message"""
        command = message.get("command")
        
        if command == "status":
            return {
                "agent": self.name,
                "status": "running" if self.running else "stopped",
                "action_count": len(self.action_history),
            }
        elif command == "execute_action":
            action = message.get("action")
            target = message.get("target")
            dry_run = message.get("dry_run", True)
            
            if action in self.allowed_actions:
                result = await self.execute_action(action, target, dry_run)
                return {
                    "status": "success",
                    "action": action,
                    "target": target,
                    "result": result,
                    "dry_run": dry_run,
                }
            else:
                return {
                    "status": "error",
                    "message": f"Action {action} not allowed",
                }
            
        return None
        
    async def determine_actions(self, alert: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Determine appropriate defense actions based on the alert"""
        actions = []
        attack_type = alert.get("attack_type", "unknown")
        source_ip = alert.get("source_ip")
        target = alert.get("target")
        username = alert.get("username")
        
        # Determine actions based on attack type
        if attack_type == "brute_force" and source_ip:
            actions.append({
                "action": "block_ip",
                "target": source_ip,
                "reason": "Brute force attack detected",
            })
            if username:
                actions.append({
                    "action": "reset_password",
                    "target": username,
                    "reason": "Potential compromised account",
                })
                
        elif attack_type == "sql_injection" and source_ip:
            actions.append({
                "action": "block_ip",
                "target": source_ip,
                "reason": "SQL injection attack detected",
            })
            
        elif attack_type == "port_scan" and source_ip:
            actions.append({
                "action": "block_ip",
                "target": source_ip,
                "reason": "Port scanning activity detected",
            })
            
        elif attack_type == "data_exfiltration" and target:
            actions.append({
                "action": "isolate_host",
                "target": target,
                "reason": "Data exfiltration detected",
            })
            
        elif attack_type == "ransomware" and target:
            actions.append({
                "action": "isolate_host",
                "target": target,
                "reason": "Potential ransomware activity",
            })
            
        return actions
        
    async def execute_actions(self, actions: List[Dict[str, Any]], dry_run: bool = True) -> List[Dict[str, Any]]:
        """Execute a list of defense actions"""
        results = []
        
        for action_data in actions:
            action = action_data.get("action")
            target = action_data.get("target")
            reason = action_data.get("reason", "Security alert")
            
            result = await self.execute_action(action, target, dry_run, reason)
            results.append(result)
            
        return results
        
    async def execute_action(self, action: str, target: str, dry_run: bool = True, reason: str = "Security alert") -> Dict[str, Any]:
        """Execute a defense action"""
        if action not in self.allowed_actions:
            return {
                "status": "error",
                "action": action,
                "target": target,
                "message": f"Action {action} not allowed",
                "dry_run": dry_run,
            }
            
        # Record the action
        action_record = {
            "id": generate_id(),
            "action": action,
            "target": target,
            "timestamp": self.get_timestamp(),
            "dry_run": dry_run,
            "reason": reason,
        }
        
        self.action_history.append(action_record)
        
        # Log the action
        await self.log(f"Defense action: {action} on {target} ({'DRY RUN' if dry_run else 'LIVE'})", "warning")
        
        # In a real implementation, this would call actual defense systems
        # For now, we'll just simulate the action
        action_record["status"] = "success"
        action_record["message"] = f"Successfully executed {action} on {target} ({'DRY RUN' if dry_run else 'LIVE'})"
        
        return action_record
        
    async def cleanup(self):
        """Cleanup resources"""
        await self.log("DefenseAgent stopped", "info")