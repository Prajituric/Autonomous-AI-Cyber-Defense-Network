from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import json
import redis.asyncio as redis

from ...core.config import settings
from ...core.utils import generate_id
from ..routes.auth import get_current_active_user, User

# Router
router = APIRouter(prefix="/defense", tags=["defense"])

# Models
class DefenseAction(BaseModel):
    action: str
    target: str
    dry_run: bool = True
    reason: Optional[str] = None

class DefenseActionResult(BaseModel):
    id: str
    action: str
    target: str
    timestamp: str
    dry_run: bool
    status: str
    message: Optional[str] = None
    reason: Optional[str] = None

# Routes
@router.post("/run", response_model=DefenseActionResult)
async def run_defense_action(
    action: DefenseAction,
    current_user: User = Depends(get_current_active_user)
):
    """Run a defense action (block IP, disable user, isolate host)"""
    # Only admin and blueteam can run defense actions
    if current_user.role not in ["admin", "blueteam"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Validate action
    allowed_actions = ["block_ip", "disable_user", "isolate_host", "reset_password"]
    if action.action not in allowed_actions:
        raise HTTPException(status_code=400, detail=f"Action not allowed. Must be one of: {', '.join(allowed_actions)}")
    
    # Connect to Redis
    redis_client = redis.Redis.from_url(settings.redis_url)
    
    try:
        # Send command to DefenseAgent
        command = {
            "command": "execute_action",
            "action": action.action,
            "target": action.target,
            "dry_run": action.dry_run,
            "reason": action.reason or "API request",
            "requested_by": current_user.username,
        }
        
        # Publish command to DefenseAgent
        await redis_client.publish("defense:commands", json.dumps(command))
        
        # In a real implementation, we would wait for a response
        # For now, we'll simulate a response
        result = {
            "id": generate_id(),
            "action": action.action,
            "target": action.target,
            "timestamp": "2023-06-01T12:00:00Z",  # Use current timestamp in production
            "dry_run": action.dry_run,
            "status": "success",
            "message": f"Successfully executed {action.action} on {action.target} ({'DRY RUN' if action.dry_run else 'LIVE'})",
            "reason": action.reason or "API request",
        }
        
        return result
    finally:
        await redis_client.close()

@router.get("/actions", response_model=List[DefenseActionResult])
async def get_defense_actions(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user)
):
    """Get a list of defense actions"""
    # In a real implementation, this would query a database
    # For now, we'll return a mock response
    actions = [
        {
            "id": "def-001",
            "action": "block_ip",
            "target": "192.168.1.100",
            "timestamp": "2023-06-01T10:00:00Z",
            "dry_run": True,
            "status": "success",
            "message": "Successfully blocked IP 192.168.1.100 (DRY RUN)",
            "reason": "Brute force attack detected",
        },
        {
            "id": "def-002",
            "action": "isolate_host",
            "target": "workstation-5",
            "timestamp": "2023-06-01T11:00:00Z",
            "dry_run": True,
            "status": "success",
            "message": "Successfully isolated host workstation-5 (DRY RUN)",
            "reason": "Ransomware activity detected",
        },
    ]
    
    return actions[skip:skip+limit]