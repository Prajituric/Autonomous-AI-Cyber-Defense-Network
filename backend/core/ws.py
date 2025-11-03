import socketio
from fastapi import FastAPI
from .config import settings
import logging

logger = logging.getLogger(__name__)

# Create Socket.IO server
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.CORS_ORIGINS
)

# Create Socket.IO app
socket_app = socketio.ASGIApp(sio)

def setup_socketio(app: FastAPI):
    """Setup Socket.IO with FastAPI app"""
    app.mount("/ws", socket_app)
    
    @sio.event
    async def connect(sid, environ):
        logger.info(f"Client connected: {sid}")
        
    @sio.event
    async def disconnect(sid):
        logger.info(f"Client disconnected: {sid}")
        
    @sio.event
    async def join_room(sid, data):
        room = data.get("room")
        if room:
            sio.enter_room(sid, room)
            logger.info(f"Client {sid} joined room: {room}")
            
    @sio.event
    async def leave_room(sid, data):
        room = data.get("room")
        if room:
            sio.leave_room(sid, room)
            logger.info(f"Client {sid} left room: {room}")

async def broadcast_to_room(room: str, event: str, data: dict):
    """Broadcast event to all clients in a room"""
    await sio.emit(event, data, room=room)
    
async def broadcast_alert(alert_data: dict):
    """Broadcast alert to all clients in the alerts room"""
    await broadcast_to_room("alerts", "new_alert", alert_data)
    
async def broadcast_log(log_data: dict):
    """Broadcast log to all clients in the logs room"""
    await broadcast_to_room("logs", "new_log", log_data)