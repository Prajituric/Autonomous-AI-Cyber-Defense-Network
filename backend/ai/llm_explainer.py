import logging
from typing import Dict, Any, List, Optional
import json
import os

class LLMExplainer:
    """
    LLM-based explainer for security alerts.
    Generates natural language explanations and recommendations for security incidents.
    """
    
    def __init__(self, model_name: str = "gpt-4"):
        """
        Initialize the LLM explainer.
        
        Args:
            model_name: Name of the LLM model to use
        """
        self.logger = logging.getLogger(__name__)
        self.model_name = model_name
        
        # In a production environment, this would be replaced with actual LLM API calls
        self.logger.info(f"Initialized LLMExplainer with model: {model_name}")
    
    def explain_alert(self, alert: Dict[str, Any], mitre_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate a natural language explanation for a security alert.
        
        Args:
            alert: The alert data
            mitre_context: Optional MITRE ATT&CK context from RAG
            
        Returns:
            Dictionary containing the explanation and structured output
        """
        try:
            # Extract key information from the alert
            attack_type = alert.get("attack_type", "unknown")
            source_ip = alert.get("source_ip", "unknown")
            target = alert.get("target", "unknown")
            severity = alert.get("severity", "medium")
            
            # In a production environment, this would be an actual LLM call
            # Here we use templates for demonstration
            
            # Generate title based on attack type
            title_templates = {
                "brute_force": f"Brute Force Attack from {source_ip}",
                "sql_injection": f"SQL Injection Attempt from {source_ip}",
                "port_scan": f"Port Scanning Activity from {source_ip}",
                "data_exfiltration": f"Data Exfiltration Detected from {target}",
                "ransomware": f"Potential Ransomware Activity on {target}"
            }
            
            title = title_templates.get(attack_type, f"Security Incident: {attack_type}")
            
            # Generate explanation based on attack type
            explanation_templates = {
                "brute_force": f"A brute force attack was detected from {source_ip} targeting {target}. "
                               f"The attacker attempted to gain unauthorized access through repeated login attempts. "
                               f"This is consistent with credential stuffing or password spraying techniques.",
                
                "sql_injection": f"A SQL injection attempt was detected from {source_ip} targeting {target}. "
                                f"The attacker tried to inject malicious SQL code into application inputs. "
                                f"This could lead to unauthorized data access or manipulation of the database.",
                
                "port_scan": f"Port scanning activity was detected from {source_ip} targeting {target}. "
                            f"The scan probed multiple ports, indicating reconnaissance activity. "
                            f"This is often a precursor to more targeted attacks.",
                
                "data_exfiltration": f"Data exfiltration was detected from {target} to {source_ip}. "
                                    f"Unusual data transfer patterns indicate potential theft of sensitive information. "
                                    f"This could result in data breach and compliance violations.",
                
                "ransomware": f"Potential ransomware activity was detected on {target}. "
                             f"Suspicious file system operations and entropy changes indicate encryption in progress. "
                             f"This could lead to data loss and operational disruption."
            }
            
            explanation = explanation_templates.get(
                attack_type, 
                f"A security incident of type {attack_type} was detected from {source_ip} targeting {target}."
            )
            
            # Generate recommendations
            recommendation_templates = {
                "brute_force": "Block the source IP address and review authentication logs. "
                               "Consider implementing rate limiting and account lockout policies.",
                
                "sql_injection": "Block the source IP address and review application logs for successful injections. "
                                "Implement input validation and parameterized queries.",
                
                "port_scan": "Monitor the source IP for further suspicious activity. "
                            "Consider implementing network segmentation and firewall rules.",
                
                "data_exfiltration": "Immediately block the connection and isolate the affected system. "
                                    "Investigate the compromised data and potential access points.",
                
                "ransomware": "Immediately isolate the affected system from the network. "
                             "Restore from clean backups and scan for persistence mechanisms."
            }
            
            recommendation = recommendation_templates.get(
                attack_type,
                "Investigate the alert and monitor for further suspicious activity."
            )
            
            # Use MITRE context if available
            mitre_tactics = []
            mitre_techniques = []
            
            if mitre_context:
                mitre_tactics = mitre_context.get("tactics", [])
                mitre_techniques = mitre_context.get("techniques", [])
            else:
                # Default MITRE mappings if no context provided
                default_mappings = {
                    "brute_force": {
                        "tactics": ["Initial Access", "Credential Access"],
                        "techniques": ["T1110 - Brute Force", "T1078 - Valid Accounts"]
                    },
                    "sql_injection": {
                        "tactics": ["Initial Access", "Execution"],
                        "techniques": ["T1190 - Exploit Public-Facing Application", "T1059 - Command and Scripting Interpreter"]
                    },
                    "port_scan": {
                        "tactics": ["Reconnaissance"],
                        "techniques": ["T1046 - Network Service Scanning"]
                    },
                    "data_exfiltration": {
                        "tactics": ["Exfiltration"],
                        "techniques": ["T1048 - Exfiltration Over Alternative Protocol", "T1567 - Exfiltration Over Web Service"]
                    },
                    "ransomware": {
                        "tactics": ["Impact"],
                        "techniques": ["T1486 - Data Encrypted for Impact", "T1489 - Service Stop"]
                    }
                }
                
                if attack_type in default_mappings:
                    mitre_tactics = default_mappings[attack_type]["tactics"]
                    mitre_techniques = default_mappings[attack_type]["techniques"]
            
            # Calculate confidence based on alert data
            confidence = "high" if alert.get("anomaly_score", 0) > 0.8 else "medium"
            if alert.get("anomaly_score", 0) < 0.6:
                confidence = "low"
            
            # Structured output
            result = {
                "title": title,
                "explanation": explanation,
                "recommendation": recommendation,
                "mitre_tactics": mitre_tactics,
                "mitre_techniques": mitre_techniques,
                "confidence": confidence,
                "impact": self._calculate_impact(attack_type, target),
                "alert_id": alert.get("id", ""),
                "timestamp": alert.get("timestamp", ""),
                "source_ip": source_ip,
                "target": target,
                "severity": severity
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error generating explanation: {str(e)}")
            return {
                "title": "Error Analyzing Alert",
                "explanation": "An error occurred while generating the explanation.",
                "recommendation": "Please review the alert manually.",
                "confidence": "low",
                "impact": "unknown",
                "mitre_tactics": [],
                "mitre_techniques": []
            }
    
    def _calculate_impact(self, attack_type: str, target: str) -> str:
        """Calculate the potential impact of an attack"""
        high_impact_attacks = ["ransomware", "data_exfiltration"]
        medium_impact_attacks = ["sql_injection", "brute_force"]
        
        if attack_type in high_impact_attacks:
            return "high"
        elif attack_type in medium_impact_attacks:
            return "medium"
        else:
            return "low"
    
    def batch_explain(self, alerts: List[Dict[str, Any]], mitre_contexts: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        """Generate explanations for multiple alerts"""
        results = []
        
        for i, alert in enumerate(alerts):
            context = mitre_contexts[i] if mitre_contexts and i < len(mitre_contexts) else None
            results.append(self.explain_alert(alert, context))
        
        return results