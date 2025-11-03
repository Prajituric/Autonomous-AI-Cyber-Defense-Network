import logging
from typing import Dict, List, Any, Optional
import json
import os
from datetime import datetime

class ReplayDataset:
    """
    Replay dataset for evaluating the Neural Fortress Live system.
    Provides functionality to replay attack scenarios and evaluate system performance.
    """
    
    def __init__(self, data_path: Optional[str] = None):
        """
        Initialize the replay dataset.
        
        Args:
            data_path: Path to the dataset directory (optional)
        """
        self.logger = logging.getLogger(__name__)
        self.data_path = data_path or os.path.join(os.path.dirname(__file__), '../../data')
        
        # Sample attack scenarios for evaluation
        self.scenarios = self._load_scenarios()
        
        self.logger.info("Initialized replay dataset")
    
    def _load_scenarios(self) -> List[Dict[str, Any]]:
        """
        Load attack scenarios from files or create sample scenarios if not available.
        
        Returns:
            List of attack scenarios
        """
        # Create sample scenarios for demonstration
        return [
            {
                "id": "scenario_001",
                "name": "Brute Force Attack",
                "description": "Multiple failed login attempts from a single source IP",
                "events": [
                    {
                        "timestamp": "2023-06-01T10:00:00Z",
                        "source_ip": "192.168.1.100",
                        "target_ip": "10.0.0.5",
                        "attack_type": "brute_force",
                        "details": {
                            "username": "admin",
                            "attempts": 5,
                            "success": False
                        }
                    },
                    {
                        "timestamp": "2023-06-01T10:00:05Z",
                        "source_ip": "192.168.1.100",
                        "target_ip": "10.0.0.5",
                        "attack_type": "brute_force",
                        "details": {
                            "username": "admin",
                            "attempts": 10,
                            "success": False
                        }
                    },
                    {
                        "timestamp": "2023-06-01T10:00:15Z",
                        "source_ip": "192.168.1.100",
                        "target_ip": "10.0.0.5",
                        "attack_type": "brute_force",
                        "details": {
                            "username": "admin",
                            "attempts": 20,
                            "success": True
                        }
                    }
                ],
                "expected_detection": True,
                "expected_response": "block_ip"
            },
            {
                "id": "scenario_002",
                "name": "SQL Injection Attack",
                "description": "SQL injection attempt against web application",
                "events": [
                    {
                        "timestamp": "2023-06-02T14:30:00Z",
                        "source_ip": "192.168.1.101",
                        "target_ip": "10.0.0.10",
                        "attack_type": "sql_injection",
                        "details": {
                            "url": "/login",
                            "payload": "' OR 1=1 --",
                            "success": False
                        }
                    },
                    {
                        "timestamp": "2023-06-02T14:30:10Z",
                        "source_ip": "192.168.1.101",
                        "target_ip": "10.0.0.10",
                        "attack_type": "sql_injection",
                        "details": {
                            "url": "/search",
                            "payload": "'; DROP TABLE users; --",
                            "success": False
                        }
                    }
                ],
                "expected_detection": True,
                "expected_response": "block_ip"
            },
            {
                "id": "scenario_003",
                "name": "Port Scanning",
                "description": "Port scanning activity from external IP",
                "events": [
                    {
                        "timestamp": "2023-06-03T08:15:00Z",
                        "source_ip": "192.168.1.102",
                        "target_ip": "10.0.0.1",
                        "attack_type": "port_scan",
                        "details": {
                            "ports": [22, 23, 25, 80, 443],
                            "method": "SYN"
                        }
                    }
                ],
                "expected_detection": True,
                "expected_response": "block_ip"
            },
            {
                "id": "scenario_004",
                "name": "Data Exfiltration",
                "description": "Unusual data transfer to external IP",
                "events": [
                    {
                        "timestamp": "2023-06-04T16:45:00Z",
                        "source_ip": "10.0.0.15",
                        "target_ip": "192.168.1.103",
                        "attack_type": "data_exfiltration",
                        "details": {
                            "data_size_mb": 250,
                            "protocol": "https",
                            "destination_port": 443
                        }
                    }
                ],
                "expected_detection": True,
                "expected_response": "isolate_host"
            },
            {
                "id": "scenario_005",
                "name": "Ransomware Activity",
                "description": "File encryption activity indicative of ransomware",
                "events": [
                    {
                        "timestamp": "2023-06-05T03:20:00Z",
                        "source_ip": "10.0.0.20",
                        "target_ip": "10.0.0.21",
                        "attack_type": "ransomware",
                        "details": {
                            "files_encrypted": 150,
                            "encryption_type": "AES-256",
                            "ransom_note": True
                        }
                    }
                ],
                "expected_detection": True,
                "expected_response": "isolate_host"
            }
        ]
    
    def get_scenario(self, scenario_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific scenario by ID.
        
        Args:
            scenario_id: The scenario ID
            
        Returns:
            The scenario data or None if not found
        """
        for scenario in self.scenarios:
            if scenario["id"] == scenario_id:
                return scenario
        return None
    
    def get_all_scenarios(self) -> List[Dict[str, Any]]:
        """
        Get all available scenarios.
        
        Returns:
            List of all scenarios
        """
        return self.scenarios
    
    def save_scenario(self, scenario: Dict[str, Any]) -> bool:
        """
        Save a new scenario to the dataset.
        
        Args:
            scenario: The scenario data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure the scenario has an ID
            if "id" not in scenario:
                scenario["id"] = f"scenario_{len(self.scenarios) + 1:03d}"
            
            # Add the scenario to the list
            self.scenarios.append(scenario)
            
            # In a real implementation, we would save to disk here
            # os.makedirs(self.data_path, exist_ok=True)
            # with open(os.path.join(self.data_path, f"{scenario['id']}.json"), 'w') as f:
            #     json.dump(scenario, f, indent=2)
            
            return True
        except Exception as e:
            self.logger.error(f"Error saving scenario: {str(e)}")
            return False
    
    def replay_scenario(self, scenario_id: str) -> List[Dict[str, Any]]:
        """
        Replay a scenario and return the events.
        
        Args:
            scenario_id: The scenario ID
            
        Returns:
            List of events in the scenario
        """
        scenario = self.get_scenario(scenario_id)
        if scenario:
            return scenario["events"]
        return []