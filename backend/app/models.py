from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_no = Column(String, unique=True, index=True, nullable=False)
    tea_variety = Column(String, nullable=False)
    fresh_leaf_weight = Column(Float, nullable=False)
    target_withering_hours = Column(Float, nullable=False)
    withering_start_time = Column(DateTime, nullable=False)
    status = Column(String, default="withering", nullable=False)
    remarks = Column(String, default="")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    moisture_records = relationship("MoistureRecord", back_populates="batch", cascade="all, delete-orphan")
    curl_records = relationship("CurlRecord", back_populates="batch", cascade="all, delete-orphan")
    equalization = relationship("LeafEqualization", back_populates="batch", uselist=False, cascade="all, delete-orphan")

class MoistureRecord(Base):
    __tablename__ = "moisture_records"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    record_time = Column(DateTime, nullable=False)
    upper_moisture = Column(Float, nullable=False)
    lower_moisture = Column(Float, nullable=False)
    recorded_by = Column(String, default="")
    created_at = Column(DateTime, default=datetime.now)

    batch = relationship("Batch", back_populates="moisture_records")

class CurlRecord(Base):
    __tablename__ = "curl_records"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    record_time = Column(DateTime, nullable=False)
    curl_percentage = Column(Float, nullable=False)
    sampled_by = Column(String, default="")
    created_at = Column(DateTime, default=datetime.now)

    batch = relationship("Batch", back_populates="curl_records")

class LeafEqualization(Base):
    __tablename__ = "leaf_equalizations"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    triggered_at = Column(DateTime, nullable=False)
    trigger_reason = Column(String, nullable=False)
    is_confirmed = Column(Boolean, default=False)
    confirmed_by = Column(String, default="")
    confirmed_at = Column(DateTime, nullable=True)
    notes = Column(String, default="")
    created_at = Column(DateTime, default=datetime.now)

    batch = relationship("Batch", back_populates="equalization")
