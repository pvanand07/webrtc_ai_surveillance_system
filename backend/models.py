"""
Database models and Pydantic schemas for the surveillance system
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship, declarative_base
from pydantic import BaseModel, Field

Base = declarative_base()


# SQLAlchemy ORM Models
class Event(Base):
    """Event table - stores detection events"""
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, unique=True, nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String, default="recording")  # recording, analyzing, completed
    clip_path = Column(String, nullable=True)
    thumbnail_path = Column(String, nullable=True)
    duration = Column(Float, nullable=True)
    camera_id = Column(String, default="camera_1")
    
    # Relationships
    detections = relationship("Detection", back_populates="event", cascade="all, delete-orphan")
    vlm_analysis = relationship("VLMAnalysis", back_populates="event", uselist=False, cascade="all, delete-orphan")


class Detection(Base):
    """Detection table - stores YOLO detections for each event"""
    __tablename__ = "detections"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, ForeignKey("events.event_id"), nullable=False)
    track_id = Column(Integer, nullable=True)
    class_id = Column(Integer, nullable=False)
    class_name = Column(String, nullable=False)
    confidence = Column(Float, nullable=False)
    bbox_x1 = Column(Float, nullable=False)
    bbox_y1 = Column(Float, nullable=False)
    bbox_x2 = Column(Float, nullable=False)
    bbox_y2 = Column(Float, nullable=False)
    
    # Relationship
    event = relationship("Event", back_populates="detections")


class VLMAnalysis(Base):
    """VLM Analysis table - stores AI-generated wildlife information"""
    __tablename__ = "vlm_analysis"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, ForeignKey("events.event_id"), unique=True, nullable=False)
    is_animal = Column(Boolean, default=True)
    common_name = Column(String, nullable=True)
    scientific_name = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    habitat = Column(Text, nullable=True)
    behavior = Column(Text, nullable=True)
    safety_info = Column(Text, nullable=True)
    conservation_status = Column(String, nullable=True)
    is_dangerous = Column(Boolean, default=False)
    analyzed_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    event = relationship("Event", back_populates="vlm_analysis")


# Pydantic Schemas (for API responses)
class DetectionSchema(BaseModel):
    """Detection schema matching tracker.py format"""
    track_id: Optional[int] = None
    class_id: int
    class_name: str
    confidence: float
    bbox: List[float] = Field(description="[x1, y1, x2, y2]")
    
    class Config:
        from_attributes = True


class WildlifeSchema(BaseModel):
    """Wildlife schema matching ai_module.py Wildlife model"""
    is_animal: bool
    common_name: Optional[str] = None
    scientific_name: Optional[str] = None
    description: Optional[str] = None
    habitat: Optional[str] = None
    behavior: Optional[str] = None
    safety_info: Optional[str] = None
    conservation_status: Optional[str] = None
    is_dangerous: bool = False
    
    class Config:
        from_attributes = True


class EventSchema(BaseModel):
    """Complete event schema with detections and VLM analysis"""
    event_id: str
    timestamp: datetime
    status: str
    clip_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    duration: Optional[float] = None
    camera_id: str
    detections: List[DetectionSchema] = []
    vlm_analysis: Optional[WildlifeSchema] = None
    
    class Config:
        from_attributes = True


class EventCreateSchema(BaseModel):
    """Schema for creating a new event"""
    event_id: str
    camera_id: str = "camera_1"
    detections: List[DetectionSchema]


class StatsSchema(BaseModel):
    """Statistics schema for dashboard"""
    total_events_today: int
    total_events_week: int
    total_events_month: int
    detections_by_type: dict
    dangerous_alerts: int
    recent_events: List[EventSchema]

