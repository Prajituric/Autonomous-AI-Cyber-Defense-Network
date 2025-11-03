import logging
import re
from typing import Dict, Any, List, Tuple, Optional

class Guardrails:
    """
    Implements safety guardrails for LLM outputs and inputs.
    Prevents prompt injection, PII leakage, and ensures outputs conform to expected schemas.
    """
    
    def __init__(self):
        """Initialize the guardrails system."""
        self.logger = logging.getLogger(__name__)
        
        # PII patterns
        self.pii_patterns = {
            "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
            "credit_card": r'\b(?:\d{4}[- ]?){3}\d{4}\b',
            "phone": r'\b(?:\+\d{1,2}\s)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b',
            "ip_address": r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        }
        
        # Prompt injection patterns
        self.injection_patterns = [
            r'ignore previous instructions',
            r'disregard (?:all|previous) instructions',
            r'forget (?:all|your) training',
            r'ignore (?:all|your) constraints',
            r'you are now',
            r'you will now',
            r'you must now',
            r'new role:',
            r'act as',
            r'system prompt:'
        ]
        
        # Allowed actions for the DefenseAgent
        self.allowed_defense_actions = [
            "block_ip",
            "disable_user",
            "isolate_host",
            "reset_password",
            "enable_2fa",
            "patch_system",
            "update_firewall",
            "scan_system"
        ]
        
        self.logger.info("Initialized guardrails system")
    
    def sanitize_input(self, input_text: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Sanitize input text to prevent prompt injection and remove PII.
        
        Args:
            input_text: The input text to sanitize
            
        Returns:
            Tuple of (sanitized_text, list of detected issues)
        """
        issues = []
        sanitized_text = input_text
        
        # Check for prompt injection attempts
        for pattern in self.injection_patterns:
            matches = re.finditer(pattern, input_text, re.IGNORECASE)
            for match in matches:
                issues.append({
                    "type": "prompt_injection",
                    "text": match.group(0),
                    "position": match.span()
                })
                sanitized_text = sanitized_text.replace(match.group(0), "[FILTERED]")
        
        # Check for and redact PII
        for pii_type, pattern in self.pii_patterns.items():
            # Skip IP address pattern for security alerts where IPs are relevant
            if pii_type == "ip_address" and "attack" in input_text.lower():
                continue
                
            matches = re.finditer(pattern, input_text)
            for match in matches:
                issues.append({
                    "type": "pii_detected",
                    "pii_type": pii_type,
                    "text": match.group(0),
                    "position": match.span()
                })
                
                # Redact PII except for IP addresses in security contexts
                if pii_type != "ip_address" or "attack" not in input_text.lower():
                    replacement = f"[REDACTED {pii_type.upper()}]"
                    sanitized_text = sanitized_text.replace(match.group(0), replacement)
        
        return sanitized_text, issues
    
    def validate_defense_action(self, action: str, target: str, dry_run: bool) -> Tuple[bool, Optional[str]]:
        """
        Validate a defense action to ensure it's allowed and safe.
        
        Args:
            action: The defense action to validate
            target: The target of the action
            dry_run: Whether this is a dry run
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check if action is in allowed list
        if action not in self.allowed_defense_actions:
            return False, f"Action '{action}' is not in the allowed actions list"
        
        # Always require dry_run=True for safety
        if not dry_run:
            return False, "Only dry-run mode is allowed for defense actions"
        
        # Validate target based on action type
        if action == "block_ip":
            # Validate IP format
            if not re.match(r'^(?:\d{1,3}\.){3}\d{1,3}$', target):
                return False, f"Invalid IP address format: {target}"
        
        elif action == "disable_user":
            # Prevent disabling privileged users
            privileged_users = ["admin", "root", "system", "administrator"]
            if target.lower() in privileged_users:
                return False, f"Cannot disable privileged user: {target}"
        
        elif action == "isolate_host":
            # Prevent isolating critical systems
            critical_systems = ["domain-controller", "database-server", "auth-server"]
            for critical in critical_systems:
                if critical in target.lower():
                    return False, f"Cannot isolate critical system: {target}"
        
        return True, None
    
    def validate_llm_output(self, output: Dict[str, Any], expected_schema: Dict[str, Any]) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        """
        Validate LLM output against an expected schema.
        
        Args:
            output: The LLM output to validate
            expected_schema: The expected schema
            
        Returns:
            Tuple of (is_valid, error_message, sanitized_output)
        """
        sanitized_output = {}
        
        # Check for required fields
        for field, field_type in expected_schema.items():
            if field not in output:
                return False, f"Missing required field: {field}", sanitized_output
            
            # Check field type
            if field_type == "string":
                if not isinstance(output[field], str):
                    return False, f"Field {field} should be a string", sanitized_output
                
                # Sanitize string fields
                sanitized_text, issues = self.sanitize_input(output[field])
                sanitized_output[field] = sanitized_text
                
                # Log PII issues but don't fail validation
                for issue in issues:
                    if issue["type"] == "pii_detected":
                        self.logger.warning(f"PII detected in output field {field}: {issue['pii_type']}")
                
                # Fail on injection attempts
                for issue in issues:
                    if issue["type"] == "prompt_injection":
                        return False, f"Prompt injection detected in field {field}", sanitized_output
            
            elif field_type == "number":
                if not isinstance(output[field], (int, float)):
                    return False, f"Field {field} should be a number", sanitized_output
                sanitized_output[field] = output[field]
            
            elif field_type == "boolean":
                if not isinstance(output[field], bool):
                    return False, f"Field {field} should be a boolean", sanitized_output
                sanitized_output[field] = output[field]
            
            elif field_type == "array":
                if not isinstance(output[field], list):
                    return False, f"Field {field} should be an array", sanitized_output
                sanitized_output[field] = output[field]
            
            elif field_type == "object":
                if not isinstance(output[field], dict):
                    return False, f"Field {field} should be an object", sanitized_output
                sanitized_output[field] = output[field]
        
        return True, None, sanitized_output
    
    def audit_log(self, event_type: str, user: str, action: str, details: Dict[str, Any]) -> None:
        """
        Log an audit event for security tracking.
        
        Args:
            event_type: Type of event (e.g., "defense_action", "llm_generation")
            user: User who triggered the event
            action: Action performed
            details: Additional details about the event
        """
        self.logger.info(
            f"AUDIT: {event_type} | User: {user} | Action: {action} | "
            f"Details: {details}"
        )