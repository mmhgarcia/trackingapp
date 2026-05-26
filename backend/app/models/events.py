from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


class EventoBase(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    aggregate_id: str
    version: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    workflow_id: str = ""
    actor_id: Optional[str] = None
    correlation_id: Optional[str] = None
    payload: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}
