import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from aiokafka import AIOKafkaConsumer
import numpy as np

from .base_agent import BaseAgent
from ..core.config import settings
from ..core.utils import extract_iocs, enrich_ip_data

logger = logging.getLogger(__name__)

class WatcherAgent(BaseAgent):
    """Agent that consumes Kafka logs, extracts IOCs, and scores anomalies"""
    
    def __init__(self, redis_client=None):
        super().__init__(name="WatcherAgent", redis_client=redis_client)
        self.kafka_consumer = None
        self.feature_extractor = None
        self.anomaly_detector = None
        
    async def setup(self):
        """Setup Kafka consumer and ML models"""
        # Setup Kafka consumer
        self.kafka_consumer = AIOKafkaConsumer(
            settings.KAFKA_TOPIC_LOGS,
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            group_id="watcher-agent",
            auto_offset_reset="latest",
            enable_auto_commit=True,
        )
        await self.kafka_consumer.start()
        
        # Subscribe to Redis channels
        await self.subscribe("watcher:commands")
        
        # Initialize ML models (lazy loading)
        await self.init_ml_models()
        
        # Start Kafka consumer task
        asyncio.create_task(self.consume_kafka_logs())
        
        await self.log("WatcherAgent setup complete", "info")
        
    async def init_ml_models(self):
        """Initialize ML models for anomaly detection"""
        try:
            # Import here to avoid loading ML libraries until needed
            from sklearn.ensemble import IsolationForest
            from ..ml.feature_extractor import FeatureExtractor
            
            # Initialize feature extractor
            self.feature_extractor = FeatureExtractor()
            
            # Initialize anomaly detector
            self.anomaly_detector = IsolationForest(
                n_estimators=100,
                max_samples="auto",
                contamination=0.1,
                random_state=42,
            )
            
            # In a real implementation, we would load pre-trained models
            # For now, we'll use an untrained model that will learn online
            await self.log("ML models initialized", "info")
            
        except ImportError as e:
            await self.log(f"Failed to initialize ML models: {e}", "error")
        
    async def consume_kafka_logs(self):
        """Consume logs from Kafka"""
        try:
            async for msg in self.kafka_consumer:
                if not self.running:
                    break
                    
                try:
                    log_data = json.loads(msg.value.decode("utf-8"))
                    await self.process_log(log_data)
                except json.JSONDecodeError:
                    await self.log("Failed to parse Kafka message", "error")
                    
        except Exception as e:
            await self.log(f"Error consuming Kafka logs: {e}", "error")
        finally:
            await self.kafka_consumer.stop()
            
    async def process_log(self, log_data: Dict[str, Any]):
        """Process a log entry from Kafka"""
        # Extract IOCs
        if "message" in log_data:
            iocs = extract_iocs(log_data["message"])
            if any(iocs.values()):
                log_data["iocs"] = iocs
                
                # Enrich IP addresses
                if iocs["ip_addresses"]:
                    enriched_ips = []
                    for ip in iocs["ip_addresses"]:
                        enriched_ips.append(enrich_ip_data(ip))
                    log_data["enriched_ips"] = enriched_ips
        
        # Score anomaly if feature extractor and anomaly detector are available
        if self.feature_extractor and self.anomaly_detector:
            features = self.feature_extractor.extract_features(log_data)
            if features is not None:
                # Reshape for single sample prediction
                features_array = np.array(features).reshape(1, -1)
                
                # Predict anomaly score (-1 for anomalies, 1 for normal)
                # Convert to 0-1 scale where 1 is most anomalous
                raw_score = self.anomaly_detector.decision_function(features_array)[0]
                anomaly_score = 1 - (raw_score + 1) / 2
                
                log_data["anomaly_score"] = float(anomaly_score)
                
                # If anomaly score is high, publish to alerts channel
                if anomaly_score > 0.7:
                    await self.publish_message("alerts", log_data)
                    await self.log(
                        f"Detected anomaly with score {anomaly_score:.2f}",
                        "warning",
                        {"log_id": log_data.get("id")}
                    )
        
        # Publish processed log
        await self.publish_message("processed_logs", log_data)
        
    async def process(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a command message"""
        command = message.get("command")
        
        if command == "status":
            return {
                "agent": self.name,
                "id": self.id,
                "status": "running" if self.running else "stopped",
                "subscribed_channels": self.subscribed_channels,
            }
        elif command == "reset_models":
            await self.init_ml_models()
            return {"status": "models_reset"}
            
        return None
        
    async def cleanup(self):
        """Cleanup resources"""
        if self.kafka_consumer:
            await self.kafka_consumer.stop()
        await self.log("WatcherAgent stopped", "info")