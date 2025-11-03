import asyncio
import logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.ws import setup_socketio
from .api.routes import auth, alerts, defense, simulate
from .agents.watcher_agent import WatcherAgent
from .agents.redteam_agent import RedTeamAgent
from .agents.blueteam_agent import BlueTeamAgent
from .agents.analyst_agent import AnalystAgent
from .agents.defense_agent import DefenseAgent
from .agents.memory_agent import MemoryAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Neural Fortress Live",
    description="Autonomous AI Cyber Defense Network",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(alerts.router)
app.include_router(defense.router)
app.include_router(simulate.router)

# Setup Socket.IO
setup_socketio(app)

# Global agent instances
agents = {}

@app.on_event("startup")
async def startup_event():
    """Initialize agents on startup"""
    logger.info("Starting Neural Fortress Live")
    
    # Initialize agents
    agents["watcher"] = WatcherAgent()
    agents["redteam"] = RedTeamAgent()
    agents["blueteam"] = BlueTeamAgent()
    agents["analyst"] = AnalystAgent()
    agents["defense"] = DefenseAgent()
    agents["memory"] = MemoryAgent()
    
    # Start agents
    for name, agent in agents.items():
        asyncio.create_task(agent.start())
        logger.info(f"Started {name} agent")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Neural Fortress Live")
    
    # Stop agents
    for name, agent in agents.items():
        await agent.stop()
        logger.info(f"Stopped {name} agent")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Neural Fortress Live",
        "description": "Autonomous AI Cyber Defense Network",
        "version": "1.0.0",
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/agents/status")
async def agents_status():
    """Get status of all agents"""
    status = {}
    for name, agent in agents.items():
        status[name] = "running" if agent.running else "stopped"
    return status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )