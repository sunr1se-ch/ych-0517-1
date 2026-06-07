from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime

from . import models, schemas, crud
from .dependencies import get_db
from .database import engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="滇红茶初制所 API",
    description="萎凋叶含水率梯度与揉捻批次放行系统",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "滇红茶初制所 - 萎凋叶含水率梯度与揉捻批次放行系统 API", "timestamp": datetime.now().isoformat()}

@app.get("/batches", response_model=List[schemas.Batch])
def read_batches(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    batches = crud.get_batches(db, skip=skip, limit=limit, status=status)
    return [crud.enrich_batch_status(db, b) for b in batches]

@app.post("/batches", response_model=schemas.Batch)
def create_batch(batch: schemas.BatchCreate, db: Session = Depends(get_db)):
    db_batch = crud.get_batch_by_no(db, batch_no=batch.batch_no)
    if db_batch:
        raise HTTPException(status_code=400, detail="批次号已存在")
    new_batch = crud.create_batch(db=db, batch=batch)
    return crud.enrich_batch_status(db, new_batch)

@app.get("/batches/{batch_id}", response_model=schemas.Batch)
def read_batch(batch_id: int, db: Session = Depends(get_db)):
    db_batch = crud.get_batch(db, batch_id=batch_id)
    if db_batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return crud.enrich_batch_status(db, db_batch)

@app.post("/batches/{batch_id}/moisture", response_model=schemas.MoistureRecord)
def create_moisture_record(
    batch_id: int,
    record: schemas.MoistureRecordCreate,
    db: Session = Depends(get_db)
):
    db_batch = crud.get_batch(db, batch_id=batch_id)
    if db_batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return crud.add_moisture_record(db=db, batch_id=batch_id, record=record)

@app.get("/batches/{batch_id}/moisture", response_model=List[schemas.MoistureRecord])
def read_moisture_records(batch_id: int, db: Session = Depends(get_db)):
    db_batch = crud.get_batch(db, batch_id=batch_id)
    if db_batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return crud.get_moisture_records(db, batch_id=batch_id)

@app.post("/batches/{batch_id}/curl", response_model=schemas.CurlRecord)
def create_curl_record(
    batch_id: int,
    record: schemas.CurlRecordCreate,
    db: Session = Depends(get_db)
):
    db_batch = crud.get_batch(db, batch_id=batch_id)
    if db_batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return crud.add_curl_record(db=db, batch_id=batch_id, record=record)

@app.get("/batches/{batch_id}/curl", response_model=List[schemas.CurlRecord])
def read_curl_records(batch_id: int, db: Session = Depends(get_db)):
    db_batch = crud.get_batch(db, batch_id=batch_id)
    if db_batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return crud.get_curl_records(db, batch_id=batch_id)

@app.get("/batches/{batch_id}/status-check", response_model=schemas.BatchStatusCheck)
def read_batch_status_check(batch_id: int, db: Session = Depends(get_db)):
    result = crud.get_batch_status_check(db, batch_id=batch_id)
    if result is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return result

@app.get("/equalization/pending", response_model=List[schemas.Batch])
def read_pending_equalizations(db: Session = Depends(get_db)):
    batches = crud.get_all_pending_equalizations(db)
    return [crud.enrich_batch_status(db, b) for b in batches]

@app.post("/equalization/{batch_id}/confirm", response_model=schemas.Batch)
def confirm_equalization(
    batch_id: int,
    confirm_data: schemas.LeafEqualizationConfirm,
    db: Session = Depends(get_db)
):
    result = crud.confirm_equalization(db, batch_id=batch_id, confirm_data=confirm_data)
    if result is None:
        raise HTTPException(status_code=400, detail="批次不存在或不处于待匀叶状态")
    return crud.enrich_batch_status(db, result)

@app.post("/batches/{batch_id}/start-rolling", response_model=schemas.Batch)
def start_rolling(batch_id: int, db: Session = Depends(get_db)):
    try:
        result = crud.record_rolling_start(db, batch_id=batch_id)
        if result is None:
            raise HTTPException(status_code=404, detail="批次不存在")
        return crud.enrich_batch_status(db, result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/config/thresholds")
def get_thresholds():
    return {
        "moisture_diff_threshold": 7.0,
        "curl_percentage_threshold": 58.0,
        "curl_consecutive_count": 2
    }
