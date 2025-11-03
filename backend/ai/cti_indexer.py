import logging
from typing import Dict, List, Any, Optional
import json
import os
from datetime import datetime

class CTIIndexer:
    """
    Cyber Threat Intelligence (CTI) indexer for storing and retrieving threat intelligence.
    Provides a simplified interface for indexing and querying threat intelligence data.
    """
    
    def __init__(self, data_path: Optional[str] = None):
        """
        Initialize the CTI indexer.
        
        Args:
            data_path: Path to the CTI data directory (optional)
        """
        self.logger = logging.getLogger(__name__)
        self.data_path = data_path or os.path.join(os.path.dirname(__file__), '../../data/cti')
        
        # In a production environment, this would use a proper vector database
        # For demonstration, we use a simple in-memory index
        self.cti_index = self._load_cti_data()
        
        self.logger.info("Initialized CTI indexer")
    
    def _load_cti_data(self) -> Dict[str, Any]:
        """
        Load CTI data from files or create a basic structure if not available.
        In production, this would load from a vector database.
        
        Returns:
            Dictionary containing CTI data
        """
        # Create a basic CTI index with sample data
        return {
            "ip_reputation": {
                "192.168.1.100": {
                    "reputation": "malicious",
                    "tags": ["botnet", "c2"],
                    "first_seen": "2023-01-15",
                    "last_seen": "2023-06-20",
                    "confidence": 0.85
                },
                "10.0.0.5": {
                    "reputation": "suspicious",
                    "tags": ["scanner"],
                    "first_seen": "2023-03-10",
                    "last_seen": "2023-06-18",
                    "confidence": 0.65
                }
            },
            "malware_signatures": {
                "ransomware_x": {
                    "type": "ransomware",
                    "indicators": ["file_encryption", "ransom_note"],
                    "first_seen": "2023-02-01",
                    "last_seen": "2023-06-15",
                    "confidence": 0.9
                },
                "trojan_y": {
                    "type": "trojan",
                    "indicators": ["data_exfiltration", "persistence"],
                    "first_seen": "2023-01-05",
                    "last_seen": "2023-06-10",
                    "confidence": 0.8
                }
            },
            "attack_patterns": {
                "brute_force": {
                    "mitre_id": "T1110",
                    "indicators": ["multiple_auth_failures", "account_lockouts"],
                    "first_seen": "2022-12-01",
                    "last_seen": "2023-06-22",
                    "confidence": 0.95
                },
                "sql_injection": {
                    "mitre_id": "T1190",
                    "indicators": ["sql_errors", "unexpected_queries"],
                    "first_seen": "2023-01-10",
                    "last_seen": "2023-06-19",
                    "confidence": 0.85
                }
            },
            "cve_data": {
                "CVE-2023-1234": {
                    "description": "SQL injection vulnerability in web application",
                    "cvss": 8.5,
                    "affected_products": ["WebApp 1.2", "WebApp 1.3"],
                    "published_date": "2023-02-15",
                    "remediation": "Update to WebApp 1.4 or apply patch"
                },
                "CVE-2023-5678": {
                    "description": "Remote code execution in server software",
                    "cvss": 9.8,
                    "affected_products": ["ServerSoft 2.1", "ServerSoft 2.2"],
                    "published_date": "2023-03-20",
                    "remediation": "Update to ServerSoft 2.3 or apply security patch"
                }
            }
        }
    
    def index_alert(self, alert: Dict[str, Any]) -> bool:
        """
        Index a new alert in the CTI database.
        
        Args:
            alert: The alert data to index
            
        Returns:
            True if indexing was successful, False otherwise
        """
        try:
            # Extract key information from the alert
            alert_id = alert.get("id", str(hash(json.dumps(alert))))
            source_ip = alert.get("source_ip")
            attack_type = alert.get("attack_type")
            timestamp = alert.get("timestamp", datetime.now().isoformat())
            
            # Update IP reputation if source IP is available
            if source_ip and source_ip in self.cti_index["ip_reputation"]:
                self.cti_index["ip_reputation"][source_ip]["last_seen"] = timestamp
                self.cti_index["ip_reputation"][source_ip]["confidence"] += 0.05
                self.cti_index["ip_reputation"][source_ip]["confidence"] = min(
                    self.cti_index["ip_reputation"][source_ip]["confidence"], 1.0
                )
            elif source_ip:
                # Add new IP to reputation database
                self.cti_index["ip_reputation"][source_ip] = {
                    "reputation": "suspicious",
                    "tags": [attack_type] if attack_type else ["unknown"],
                    "first_seen": timestamp,
                    "last_seen": timestamp,
                    "confidence": 0.5
                }
            
            # Update attack pattern data if attack type is available
            if attack_type and attack_type in self.cti_index["attack_patterns"]:
                self.cti_index["attack_patterns"][attack_type]["last_seen"] = timestamp
                self.cti_index["attack_patterns"][attack_type]["confidence"] += 0.02
                self.cti_index["attack_patterns"][attack_type]["confidence"] = min(
                    self.cti_index["attack_patterns"][attack_type]["confidence"], 1.0
                )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error indexing alert: {str(e)}")
            return False
    
    def query_ip(self, ip_address: str) -> Dict[str, Any]:
        """
        Query information about an IP address.
        
        Args:
            ip_address: The IP address to query
            
        Returns:
            Dictionary containing IP reputation information
        """
        try:
            if ip_address in self.cti_index["ip_reputation"]:
                return self.cti_index["ip_reputation"][ip_address]
            return {
                "reputation": "unknown",
                "tags": [],
                "first_seen": None,
                "last_seen": None,
                "confidence": 0.0
            }
        except Exception as e:
            self.logger.error(f"Error querying IP: {str(e)}")
            return {
                "reputation": "unknown",
                "tags": [],
                "first_seen": None,
                "last_seen": None,
                "confidence": 0.0
            }
    
    def query_attack_pattern(self, attack_type: str) -> Dict[str, Any]:
        """
        Query information about an attack pattern.
        
        Args:
            attack_type: The attack type to query
            
        Returns:
            Dictionary containing attack pattern information
        """
        try:
            if attack_type in self.cti_index["attack_patterns"]:
                return self.cti_index["attack_patterns"][attack_type]
            return {
                "mitre_id": None,
                "indicators": [],
                "first_seen": None,
                "last_seen": None,
                "confidence": 0.0
            }
        except Exception as e:
            self.logger.error(f"Error querying attack pattern: {str(e)}")
            return {
                "mitre_id": None,
                "indicators": [],
                "first_seen": None,
                "last_seen": None,
                "confidence": 0.0
            }
    
    def query_cve(self, cve_id: str) -> Dict[str, Any]:
        """
        Query information about a CVE.
        
        Args:
            cve_id: The CVE ID to query
            
        Returns:
            Dictionary containing CVE information
        """
        try:
            if cve_id in self.cti_index["cve_data"]:
                return self.cti_index["cve_data"][cve_id]
            return {
                "description": None,
                "cvss": None,
                "affected_products": [],
                "published_date": None,
                "remediation": None
            }
        except Exception as e:
            self.logger.error(f"Error querying CVE: {str(e)}")
            return {
                "description": None,
                "cvss": None,
                "affected_products": [],
                "published_date": None,
                "remediation": None
            }
    
    def get_related_intelligence(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get related intelligence for an alert.
        
        Args:
            alert: The alert data
            
        Returns:
            Dictionary containing related intelligence
        """
        try:
            result = {
                "ip_intelligence": {},
                "attack_pattern": {},
                "related_cves": []
            }
            
            # Get IP intelligence
            source_ip = alert.get("source_ip")
            if source_ip:
                result["ip_intelligence"] = self.query_ip(source_ip)
            
            # Get attack pattern intelligence
            attack_type = alert.get("attack_type")
            if attack_type:
                result["attack_pattern"] = self.query_attack_pattern(attack_type)
            
            # Find related CVEs based on attack type
            if attack_type == "sql_injection":
                for cve_id, cve_data in self.cti_index["cve_data"].items():
                    if "sql injection" in cve_data["description"].lower():
                        result["related_cves"].append({
                            "id": cve_id,
                            **cve_data
                        })
            elif attack_type == "ransomware":
                for cve_id, cve_data in self.cti_index["cve_data"].items():
                    if "remote code execution" in cve_data["description"].lower():
                        result["related_cves"].append({
                            "id": cve_id,
                            **cve_data
                        })
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error getting related intelligence: {str(e)}")
            return {
                "ip_intelligence": {},
                "attack_pattern": {},
                "related_cves": []
            }