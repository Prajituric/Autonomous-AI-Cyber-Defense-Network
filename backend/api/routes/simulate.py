from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import json
import redis.asyncio as redis

from ...core.config import settings
from ...core.utils import generate_id
from ..routes.auth import get_current_active_user, User

# Router
router = APIRouter(prefix="/simulate", tags=["simulate"])

# Models
class AttackSimulation(BaseModel):
    attack_type: str
    target: Optional[str] = None
    duration: Optional[int] = 60  # Duration in seconds
    intensity: Optional[int] = 5  # 1-10 scale

class SimulationResult(BaseModel):
    id: str
    attack_type: str
    target: Optional[str] = None
    status: str
    message: str

# Routes
@router.post("/attack", response_model=SimulationResult)
async def simulate_attack(
    simulation: AttackSimulation,
    current_user: User = Depends(get_current_active_user)
):
    """Simulate an attack using the RedTeamAgent"""
    # Only admin and redteam can simulate attacks
    if current_user.role not in ["admin", "redteam"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Validate attack type
    allowed_attacks = ["brute_force", "sql_injection", "port_scan", "data_exfiltration", "ransomware"]
    if simulation.attack_type not in allowed_attacks:
        raise HTTPException(status_code=400, detail=f"Attack type not allowed. Must be one of: {', '.join(allowed_attacks)}")
    
    # Connect to Redis
    redis_client = redis.Redis.from_url(settings.redis_url)
    
    try:
        # Generate simulation ID
        simulation_id = generate_id()
        
        # Send command to RedTeamAgent
        command = {
            "command": "start_attack",
            "attack_type": simulation.attack_type,
            "target": simulation.target or "random",
            "duration": simulation.duration,
            "intensity": simulation.intensity,
            "simulation_id": simulation_id,
            "requested_by": current_user.username,
        }
        
        # Publish command to RedTeamAgent
        await redis_client.publish("redteam:commands", json.dumps(command))
        
        return {
            "id": simulation_id,
            "attack_type": simulation.attack_type,
            "target": simulation.target or "random",
            "status": "started",
            "message": f"Started {simulation.attack_type} simulation against {simulation.target or 'random target'}"
        }
    finally:
        await redis_client.close()

@router.post("/stop/{simulation_id}", response_model=SimulationResult)
async def stop_simulation(
    simulation_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Stop an ongoing attack simulation"""
    # Only admin and redteam can stop simulations
    if current_user.role not in ["admin", "redteam"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Connect to Redis
    redis_client = redis.Redis.from_url(settings.redis_url)
    
    try:
        # Send command to RedTeamAgent
        command = {
            "command": "stop_attack",
            "simulation_id": simulation_id,
            "requested_by": current_user.username,
        }
        
        # Publish command to RedTeamAgent
        await redis_client.publish("redteam:commands", json.dumps(command))
        
        return {
            "id": simulation_id,
            "attack_type": "unknown",  # We don't know the attack type here
            "status": "stopped",
            "message": f"Stopped simulation {simulation_id}"
        }
    finally:
        await redis_client.close()

@router.get("/status/{simulation_id}", response_model=SimulationResult)
async def get_simulation_status(
    simulation_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get the status of an attack simulation"""
    # In a real implementation, this would query a database
    # For now, we'll return a mock response
    return {
        "id": simulation_id,
        "attack_type": "brute_force",  # Mock data
        "target": "192.168.1.100",  # Mock data
        "status": "running",
        "message": f"Simulation {simulation_id} is running"
    }