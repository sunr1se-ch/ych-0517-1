from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class MoistureRecordBase(BaseModel):
    upper_moisture: float = Field(..., ge=0, le=100)
    lower_moisture: float = Field(..., ge=0, le=100)
    recorded_by: Optional[str] = ""
    record_time: Optional[datetime] = None

class MoistureRecordCreate(MoistureRecordBase):
    pass

class MoistureRecord(MoistureRecordBase):
    id: int
    batch_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class CurlRecordBase(BaseModel):
    curl_percentage: float = Field(..., ge=0, le=100)
    sampled_by: Optional[str] = ""
    record_time: Optional[datetime] = None

class CurlRecordCreate(CurlRecordBase):
    pass

class CurlRecord(CurlRecordBase):
    id: int
    batch_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class LeafEqualizationBase(BaseModel):
    notes: Optional[str] = ""

class LeafEqualizationConfirm(LeafEqualizationBase):
    confirmed_by: str

class LeafEqualization(LeafEqualizationBase):
    id: int
    batch_id: int
    triggered_at: datetime
    trigger_reason: str
    is_confirmed: bool
    confirmed_by: str
    confirmed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class BatchBase(BaseModel):
    batch_no: str
    tea_variety: str
    fresh_leaf_weight: float = Field(..., gt=0)
    target_withering_hours: float = Field(..., gt=0)
    withering_start_time: datetime
    remarks: Optional[str] = ""

class BatchCreate(BatchBase):
    pass

class Batch(BatchBase):
    id: int
    status: str
    created_at: datetime
    updated_at: datetime
    moisture_records: List[MoistureRecord] = []
    curl_records: List[CurlRecord] = []
    equalization: Optional[LeafEqualization] = None
    moisture_diff: Optional[float] = None
    withering_hours: Optional[float] = None
    last_curl: Optional[float] = None
    is_target_reached: Optional[bool] = None
    needs_equalization: Optional[bool] = None

    class Config:
        from_attributes = True

class BatchStatusCheck(BaseModel):
    batch_id: int
    status: str
    is_target_reached: bool
    moisture_diff: float
    last_two_curls: List[float]
    needs_equalization: bool
    reason: str
    can_start_rolling: bool
