from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
import json
import asyncio

from ...core.utils import generate_id
from ...core.ws import socket_manager
from ..routes.auth import get_current_active_user, User

# Router
router = APIRouter(prefix="/alerts", tags=["alerts"])

# Models
class Alert(BaseModel):
    id: str
    timestamp: str
    attack_type: str
    source_ip: Optional[str] = None
    target: Optional[str] = None
    severity: str
    anomaly_score: float
    mitre: Optional[dict] = None
    analysis: Optional[dict] = None
    defense_actions: Optional[list] = None

# Mock database - in production, use a real database
alerts_db = {}

# Routes
@router.get("/", response_model=List[Alert])
async def get_alerts(
    skip: int = 0, 
    limit: int = 100, 
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_active_user)
):
    """Get a list of alerts with optional filtering"""
    filtered_alerts = list(alerts_db.values())
    
    # Filter by severity if specified
    if severity:
        filtered_alerts = [alert for alert in filtered_alerts if alert["severity"] == severity]
    
    # Sort by timestamp (newest first)
    filtered_alerts.sort(key=lambda x: x["timestamp"], reverse=True)
    
    return filtered_alerts[skip:skip+limit]

@router.get("/{alert_id}", response_model=Alert)
async def get_alert(
    alert_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get details of a specific alert"""
    if alert_id not in alerts_db:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return alerts_db[alert_id]

@router.post("/", response_model=Alert)
async def create_alert(
    alert: Alert,
    current_user: User = Depends(get_current_active_user)
):
    """Create a new alert (for testing purposes)"""
    # Only admin and redteam can create alerts
    if current_user.role not in ["admin", "redteam"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Store the alert
    alerts_db[alert.id] = alert.dict()
    
    # Broadcast the alert to WebSocket clients
    await socket_manager.broadcast_to_room(
        "alerts",
        "new_alert",
        alert.dict()
    )
    
    return alert

@router.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for streaming alerts in real-time"""
    await websocket.accept()
    
    # Add client to the alerts room
    socket_manager.add_client(websocket)
    socket_manager.join_room(websocket, "alerts")
    
    try:
        # Send the 10 most recent alerts on connection
        recent_alerts = list(alerts_db.values())
        recent_alerts.sort(key=lambda x: x["timestamp"], reverse=True)
        recent_alerts = recent_alerts[:10]
        
        await websocket.send_json({
            "event": "recent_alerts",
            "data": recent_alerts
        })
        
        # Keep the connection alive
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                # Handle client messages if needed
                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except json.JSONDecodeError:
                pass
            
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        socket_manager.remove_client(websocket)

# Helper function to add an alert to the database and broadcast it
async def add_alert_and_broadcast(alert_data):
    """Add an alert to the database and broadcast it to WebSocket clients"""
    # Generate ID if not provided
    if "id" not in alert_data:
        alert_data["id"] = generate_id()
    
    # Store the alert
    alerts_db[alert_data["id"]] = alert_data
    
    # Broadcast the alert to WebSocket clients
    await socket_manager.broadcast_to_room(
        "alerts",
        "new_alert",
        alert_data
    )
    
    return alert_data