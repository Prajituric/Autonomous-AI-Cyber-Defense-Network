import logging
from typing import Any, Dict, Optional

from .base_agent import BaseAgent
from ..core.utils import generate_id

logger = logging.getLogger(__name__)

class BlueTeamAgent(BaseAgent):
    """Agent that analyzes anomalies, matches MITRE TTPs via RAG, and escalates threats"""
    
    def __init__(self, redis_client=None):
        super().__init__(name="BlueTeamAgent", redis_client=redis_client)
        self.rag_client = None
        
    async def setup(self):
        """Setup agent"""
        await self.subscribe("alerts")
        await self.subscribe("blueteam:commands")
        await self.log("BlueTeamAgent setup complete", "info")
        
    async def process(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process an alert message"""
        # Check if this is a command
        if "command" in message:
            return await self.process_command(message)
            
        # Process alert
        alert_id = message.get("id", generate_id())
        attack_type = message.get("attack_type")
        
        # Enrich alert with MITRE ATT&CK information
        enriched_alert = await self.enrich_with_mitre(message)
        
        # Calculate threat score
        threat_score = await self.calculate_threat_score(enriched_alert)
        enriched_alert["threat_score"] = threat_score
        
        # Determine if this needs escalation
        if threat_score > 0.7:
            enriched_alert["requires_escalation"] = True
            await self.publish_message("escalated_alerts", enriched_alert)
            await self.log(f"Escalated alert {alert_id} with threat score {threat_score:.2f}", "warning")
        else:
            enriched_alert["requires_escalation"] = False
            
        # Send to analyst for reporting
        await self.publish_message("analyst:input", enriched_alert)
        
        return enriched_alert
        
    async def process_command(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a command message"""
        command = message.get("command")
        
        if command == "status":
            return {
                "agent": self.name,
                "status": "running" if self.running else "stopped",
            }
            
        return None
        
    async def enrich_with_mitre(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich alert with MITRE ATT&CK information"""
        # In a real implementation, this would query a RAG system with MITRE ATT&CK data
        # For now, we'll use a simple mapping
        attack_type = alert.get("attack_type", "unknown")
        
        mitre_mapping = {
            "brute_force": {
                "tactic": "Credential Access",
                "technique": "Brute Force",
                "technique_id": "T1110",
                "description": "Adversaries may use brute force techniques to gain access to accounts when passwords are unknown or when password hashes are obtained.",
                "mitigation": "Use multi-factor authentication and account lockout policies.",
            },
            "sql_injection": {
                "tactic": "Initial Access",
                "technique": "Exploit Public-Facing Application",
                "technique_id": "T1190",
                "description": "Adversaries may attempt to exploit vulnerabilities in public-facing applications to gain access to systems.",
                "mitigation": "Use parameterized queries and input validation.",
            },
            "port_scan": {
                "tactic": "Discovery",
                "technique": "Network Service Scanning",
                "technique_id": "T1046",
                "description": "Adversaries may attempt to get a listing of services running on remote hosts, including those that may be vulnerable to remote software exploitation.",
                "mitigation": "Filter network traffic and use network intrusion detection systems.",
            },
            "data_exfiltration": {
                "tactic": "Exfiltration",
                "technique": "Exfiltration Over Alternative Protocol",
                "technique_id": "T1048",
                "description": "Adversaries may steal data by exfiltrating it over a different protocol than that of the existing command and control channel.",
                "mitigation": "Monitor for unusual outbound network traffic and data transfers.",
            },
            "ransomware": {
                "tactic": "Impact",
                "technique": "Data Encrypted for Impact",
                "technique_id": "T1486",
                "description": "Adversaries may encrypt data on target systems or on large numbers of systems in a network to interrupt availability to system and network resources.",
                "mitigation": "Maintain regular backups and implement application controls.",
            },
        }
        
        # Add MITRE information to the alert
        if attack_type in mitre_mapping:
            alert["mitre"] = mitre_mapping[attack_type]
        else:
            alert["mitre"] = {
                "tactic": "Unknown",
                "technique": "Unknown",
                "technique_id": "Unknown",
                "description": "No matching MITRE ATT&CK technique found.",
                "mitigation": "General security best practices apply.",
            }
            
        return alert
        
    async def calculate_threat_score(self, alert: Dict[str, Any]) -> float:
        """Calculate threat score based on alert data"""
        # Base score from anomaly score if available
        base_score = alert.get("anomaly_score", 0.5)
        
        # Adjust based on severity
        severity_mapping = {
            "critical": 0.4,
            "high": 0.3,
            "medium": 0.2,
            "low": 0.1,
            "info": 0.0,
        }
        severity_score = severity_mapping.get(alert.get("severity", "medium"), 0.2)
        
        # Adjust based on attack type
        attack_type_mapping = {
            "ransomware": 0.3,
            "data_exfiltration": 0.25,
            "sql_injection": 0.2,
            "brute_force": 0.15,
            "port_scan": 0.1,
        }
        attack_score = attack_type_mapping.get(alert.get("attack_type", "unknown"), 0.1)
        
        # Calculate final score (capped at 1.0)
        threat_score = min(base_score + severity_score + attack_score, 1.0)
        
        return threat_score
        
    async def cleanup(self):
        """Cleanup resources"""
        await self.log("BlueTeamAgent stopped", "info")