import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

def generate_id() -> str:
    """Generate a unique ID"""
    return str(uuid.uuid4())

def current_timestamp() -> str:
    """Get current timestamp in ISO format"""
    return datetime.utcnow().isoformat()

def parse_json(json_str: str) -> Dict[str, Any]:
    """Parse JSON string to dictionary"""
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing JSON: {e}")
        return {}

def format_log_entry(
    log_type: str,
    message: str,
    source: str,
    severity: str = "info",
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Format log entry for consistent logging"""
    return {
        "id": generate_id(),
        "timestamp": current_timestamp(),
        "type": log_type,
        "message": message,
        "source": source,
        "severity": severity,
        "metadata": metadata or {},
    }

def extract_iocs(text: str) -> Dict[str, List[str]]:
    """Extract Indicators of Compromise from text"""
    # Simple regex-based IOC extraction (placeholder)
    import re
    
    iocs = {
        "ip_addresses": [],
        "domains": [],
        "urls": [],
        "hashes": [],
        "emails": [],
    }
    
    # IP address regex (simple version)
    ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
    iocs["ip_addresses"] = re.findall(ip_pattern, text)
    
    # Domain regex (simple version)
    domain_pattern = r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}\b'
    iocs["domains"] = re.findall(domain_pattern, text)
    
    # URL regex (simple version)
    url_pattern = r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
    iocs["urls"] = re.findall(url_pattern, text)
    
    # MD5 hash regex
    md5_pattern = r'\b[a-fA-F0-9]{32}\b'
    # SHA1 hash regex
    sha1_pattern = r'\b[a-fA-F0-9]{40}\b'
    # SHA256 hash regex
    sha256_pattern = r'\b[a-fA-F0-9]{64}\b'
    
    iocs["hashes"] = (
        re.findall(md5_pattern, text) +
        re.findall(sha1_pattern, text) +
        re.findall(sha256_pattern, text)
    )
    
    # Email regex
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    iocs["emails"] = re.findall(email_pattern, text)
    
    return iocs

def enrich_ip_data(ip: str) -> Dict[str, Any]:
    """Enrich IP address with geolocation and other data (placeholder)"""
    # In a real implementation, this would call a geolocation API
    return {
        "ip": ip,
        "country": "Unknown",
        "city": "Unknown",
        "asn": "Unknown",
        "isp": "Unknown",
        "is_tor": False,
        "is_proxy": False,
        "is_datacenter": False,
        "risk_score": 0,
    }

def calculate_severity(anomaly_score: float) -> str:
    """Calculate severity based on anomaly score"""
    if anomaly_score >= 0.8:
        return "critical"
    elif anomaly_score >= 0.6:
        return "high"
    elif anomaly_score >= 0.4:
        return "medium"
    elif anomaly_score >= 0.2:
        return "low"
    else:
        return "info"