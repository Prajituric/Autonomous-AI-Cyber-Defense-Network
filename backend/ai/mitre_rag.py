import logging
from typing import Dict, Any, List, Optional
import json
import os
import re

class MitreRAG:
    """
    Retrieval Augmented Generation (RAG) system for MITRE ATT&CK framework.
    Provides context from the MITRE knowledge base for security alerts.
    """
    
    def __init__(self, vector_db_path: Optional[str] = None):
        """
        Initialize the MITRE RAG system.
        
        Args:
            vector_db_path: Path to the vector database (optional)
        """
        self.logger = logging.getLogger(__name__)
        self.vector_db_path = vector_db_path
        
        # In a production environment, this would be a real vector database
        # For demonstration, we use a simple in-memory knowledge base
        self.knowledge_base = self._load_mitre_knowledge()
        
        self.logger.info("Initialized MITRE RAG system")
    
    def _load_mitre_knowledge(self) -> Dict[str, Any]:
        """
        Load MITRE ATT&CK knowledge base.
        In production, this would load from a vector database.
        
        Returns:
            Dictionary containing MITRE knowledge
        """
        # Simplified MITRE ATT&CK knowledge base for demonstration
        return {
            "techniques": {
                "T1110": {
                    "id": "T1110",
                    "name": "Brute Force",
                    "description": "Adversaries may use brute force techniques to gain access to accounts when passwords are unknown or when password hashes are obtained.",
                    "tactics": ["Credential Access"],
                    "mitigations": [
                        "Use multi-factor authentication",
                        "Implement account lockout policies",
                        "Use strong passwords and password managers"
                    ],
                    "detection": "Monitor for authentication failures, especially from the same source over a short period."
                },
                "T1190": {
                    "id": "T1190",
                    "name": "Exploit Public-Facing Application",
                    "description": "Adversaries may attempt to exploit vulnerabilities in public-facing applications to gain access to systems.",
                    "tactics": ["Initial Access"],
                    "mitigations": [
                        "Apply security patches",
                        "Implement web application firewalls",
                        "Use application allow lists"
                    ],
                    "detection": "Monitor for unusual application behavior, error messages, and access patterns."
                },
                "T1046": {
                    "id": "T1046",
                    "name": "Network Service Scanning",
                    "description": "Adversaries may scan for network services to identify potential targets and vulnerabilities.",
                    "tactics": ["Discovery"],
                    "mitigations": [
                        "Filter network traffic",
                        "Use network intrusion detection systems",
                        "Implement network segmentation"
                    ],
                    "detection": "Monitor for connection attempts to multiple ports in a short time period."
                },
                "T1048": {
                    "id": "T1048",
                    "name": "Exfiltration Over Alternative Protocol",
                    "description": "Adversaries may steal data by exfiltrating it over a different protocol than the one used for the primary communication channel.",
                    "tactics": ["Exfiltration"],
                    "mitigations": [
                        "Monitor and block uncommon data flows",
                        "Implement data loss prevention",
                        "Use egress filtering"
                    ],
                    "detection": "Monitor for unusual outbound traffic patterns and data transfers."
                },
                "T1486": {
                    "id": "T1486",
                    "name": "Data Encrypted for Impact",
                    "description": "Adversaries may encrypt data on target systems to disrupt operations and demand ransom payments.",
                    "tactics": ["Impact"],
                    "mitigations": [
                        "Maintain regular backups",
                        "Implement application control",
                        "Use behavior-based detection"
                    ],
                    "detection": "Monitor for mass file modifications and high entropy changes."
                }
            },
            "tactics": {
                "Initial Access": {
                    "id": "TA0001",
                    "name": "Initial Access",
                    "description": "Techniques used to gain initial access to a network or system."
                },
                "Execution": {
                    "id": "TA0002",
                    "name": "Execution",
                    "description": "Techniques used to execute code on a target system."
                },
                "Persistence": {
                    "id": "TA0003",
                    "name": "Persistence",
                    "description": "Techniques used to maintain access to a system."
                },
                "Credential Access": {
                    "id": "TA0006",
                    "name": "Credential Access",
                    "description": "Techniques used to steal credentials like account names and passwords."
                },
                "Discovery": {
                    "id": "TA0007",
                    "name": "Discovery",
                    "description": "Techniques used to gain knowledge about the system and network."
                },
                "Exfiltration": {
                    "id": "TA0010",
                    "name": "Exfiltration",
                    "description": "Techniques used to steal data from the network."
                },
                "Impact": {
                    "id": "TA0040",
                    "name": "Impact",
                    "description": "Techniques used to disrupt operations and compromise integrity."
                }
            }
        }
    
    def query(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """
        Query the MITRE knowledge base for context relevant to an alert.
        
        Args:
            alert: The alert data
            
        Returns:
            Dictionary containing relevant MITRE context
        """
        try:
            # Extract key information from the alert
            attack_type = alert.get("attack_type", "unknown")
            
            # Map attack types to MITRE technique IDs
            technique_mapping = {
                "brute_force": ["T1110"],
                "sql_injection": ["T1190"],
                "port_scan": ["T1046"],
                "data_exfiltration": ["T1048"],
                "ransomware": ["T1486"]
            }
            
            # Get relevant technique IDs
            technique_ids = technique_mapping.get(attack_type, [])
            
            # If no direct mapping, try to infer from alert content
            if not technique_ids:
                technique_ids = self._infer_techniques(alert)
            
            # Retrieve technique details
            techniques = []
            tactics = set()
            mitigations = []
            
            for technique_id in technique_ids:
                if technique_id in self.knowledge_base["techniques"]:
                    technique = self.knowledge_base["techniques"][technique_id]
                    techniques.append({
                        "id": technique["id"],
                        "name": technique["name"],
                        "description": technique["description"]
                    })
                    
                    # Add tactics
                    for tactic in technique.get("tactics", []):
                        tactics.add(tactic)
                    
                    # Add mitigations
                    mitigations.extend(technique.get("mitigations", []))
            
            # Get tactic details
            tactic_details = []
            for tactic in tactics:
                if tactic in self.knowledge_base["tactics"]:
                    tactic_details.append({
                        "id": self.knowledge_base["tactics"][tactic]["id"],
                        "name": tactic,
                        "description": self.knowledge_base["tactics"][tactic]["description"]
                    })
            
            # Construct result
            result = {
                "techniques": techniques,
                "tactics": tactic_details,
                "mitigations": mitigations
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error querying MITRE knowledge base: {str(e)}")
            return {
                "techniques": [],
                "tactics": [],
                "mitigations": []
            }
    
    def _infer_techniques(self, alert: Dict[str, Any]) -> List[str]:
        """
        Infer MITRE techniques from alert content when no direct mapping exists.
        
        Args:
            alert: The alert data
            
        Returns:
            List of inferred technique IDs
        """
        # Simple keyword-based inference
        content = json.dumps(alert).lower()
        
        if "password" in content or "login" in content or "credential" in content:
            return ["T1110"]
        elif "sql" in content or "injection" in content or "database" in content:
            return ["T1190"]
        elif "scan" in content or "port" in content or "discovery" in content:
            return ["T1046"]
        elif "exfil" in content or "data transfer" in content or "upload" in content:
            return ["T1048"]
        elif "encrypt" in content or "ransom" in content or "bitcoin" in content:
            return ["T1486"]
        else:
            return []
    
    def get_technique_details(self, technique_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific MITRE technique.
        
        Args:
            technique_id: The MITRE technique ID (e.g., "T1110")
            
        Returns:
            Dictionary containing technique details or None if not found
        """
        if technique_id in self.knowledge_base["techniques"]:
            return self.knowledge_base["techniques"][technique_id]
        return None