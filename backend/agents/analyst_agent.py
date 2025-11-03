import logging
import json
from typing import Any, Dict, Optional

from .base_agent import BaseAgent
from ..core.utils import generate_id

logger = logging.getLogger(__name__)

class AnalystAgent(BaseAgent):
    """Agent that generates natural-language LLM reports with structured output"""
    
    def __init__(self, redis_client=None, llm_client=None):
        super().__init__(name="AnalystAgent", redis_client=redis_client)
        self.llm_client = llm_client
        
    async def setup(self):
        """Setup agent"""
        await self.subscribe("analyst:input")
        await self.subscribe("analyst:commands")
        await self.log("AnalystAgent setup complete", "info")
        
    async def process(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process an alert message"""
        # Check if this is a command
        if "command" in message:
            return await self.process_command(message)
            
        # Process alert for analysis
        alert_id = message.get("id", generate_id())
        
        # Generate LLM analysis
        analysis = await self.generate_analysis(message)
        
        # Add analysis to the alert
        message["analysis"] = analysis
        
        # Publish the analyzed alert
        await self.publish_message("analyzed_alerts", message)
        await self.log(f"Generated analysis for alert {alert_id}", "info")
        
        return message
        
    async def process_command(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a command message"""
        command = message.get("command")
        
        if command == "status":
            return {
                "agent": self.name,
                "status": "running" if self.running else "stopped",
            }
            
        return None
        
    async def generate_analysis(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """Generate LLM analysis for an alert"""
        # In a real implementation, this would call an LLM API
        # For now, we'll use a template-based approach
        
        attack_type = alert.get("attack_type", "unknown")
        source_ip = alert.get("source_ip", "unknown")
        target = alert.get("target", "unknown")
        mitre = alert.get("mitre", {})
        
        # Template-based analysis
        title_templates = {
            "brute_force": f"Brute Force Attack from {source_ip} targeting {target}",
            "sql_injection": f"SQL Injection Attempt from {source_ip} targeting {target}",
            "port_scan": f"Port Scanning Activity from {source_ip} targeting {target}",
            "data_exfiltration": f"Data Exfiltration Detected from {target} to {source_ip}",
            "ransomware": f"Potential Ransomware Activity on {target}",
        }
        
        impact_templates = {
            "brute_force": "Potential unauthorized access to user accounts, leading to data theft or privilege escalation.",
            "sql_injection": "Database compromise, unauthorized data access, and potential for complete system takeover.",
            "port_scan": "Reconnaissance activity that may precede a targeted attack by identifying vulnerable services.",
            "data_exfiltration": "Loss of sensitive data, intellectual property, or customer information.",
            "ransomware": "System encryption, business disruption, and potential data loss if backups are inadequate.",
        }
        
        # Generate structured analysis
        analysis = {
            "title": title_templates.get(attack_type, f"Security Alert: {attack_type.replace('_', ' ').title()} Detected"),
            "tactic": mitre.get("tactic", "Unknown"),
            "technique": mitre.get("technique", "Unknown"),
            "technique_id": mitre.get("technique_id", "Unknown"),
            "impact": impact_templates.get(attack_type, "Potential security breach with unknown impact."),
            "confidence": min(alert.get("anomaly_score", 0.5) + 0.2, 0.95),  # Adjust confidence based on anomaly score
            "remediation": mitre.get("mitigation", "Investigate the alert and follow security best practices."),
            "summary": f"A {attack_type.replace('_', ' ')} attack was detected from {source_ip} targeting {target}. " +
                      f"This is classified as {mitre.get('tactic', 'Unknown')} tactic using {mitre.get('technique', 'Unknown')} technique. " +
                      f"Recommended action: {mitre.get('mitigation', 'Investigate and follow security protocols.')}",
        }
        
        return analysis
        
    async def cleanup(self):
        """Cleanup resources"""
        await self.log("AnalystAgent stopped", "info")