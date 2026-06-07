from datetime import datetime
from sqlalchemy.orm import Session
from . import models, schemas
from typing import Optional, Tuple

MOISTURE_DIFF_THRESHOLD = 7.0
CURL_PERCENTAGE_THRESHOLD = 58.0
CURL_CONSECUTIVE_COUNT = 2

def get_batch(db: Session, batch_id: int):
    return db.query(models.Batch).filter(models.Batch.id == batch_id).first()

def get_batch_by_no(db: Session, batch_no: str):
    return db.query(models.Batch).filter(models.Batch.batch_no == batch_no).first()

def get_batches(db: Session, skip: int = 0, limit: int = 100, status: Optional[str] = None):
    query = db.query(models.Batch)
    if status:
        query = query.filter(models.Batch.status == status)
    return query.order_by(models.Batch.created_at.desc()).offset(skip).limit(limit).all()

def create_batch(db: Session, batch: schemas.BatchCreate):
    db_batch = models.Batch(**batch.model_dump())
    db.add(db_batch)
    db.commit()
    db.refresh(db_batch)
    return db_batch

def add_moisture_record(db: Session, batch_id: int, record: schemas.MoistureRecordCreate):
    record_data = record.model_dump()
    if record_data.get("record_time") is None:
        record_data["record_time"] = datetime.now()
    db_record = models.MoistureRecord(**record_data, batch_id=batch_id)
    db.add(db_record)

    batch = get_batch(db, batch_id)
    if batch:
        batch.updated_at = datetime.now()
        check_and_update_batch_status(db, batch)

    db.commit()
    db.refresh(db_record)
    return db_record

def add_curl_record(db: Session, batch_id: int, record: schemas.CurlRecordCreate):
    record_data = record.model_dump()
    if record_data.get("record_time") is None:
        record_data["record_time"] = datetime.now()
    db_record = models.CurlRecord(**record_data, batch_id=batch_id)
    db.add(db_record)

    batch = get_batch(db, batch_id)
    if batch:
        batch.updated_at = datetime.now()
        check_and_update_batch_status(db, batch)

    db.commit()
    db.refresh(db_record)
    return db_record

def get_moisture_records(db: Session, batch_id: int):
    return db.query(models.MoistureRecord).filter(
        models.MoistureRecord.batch_id == batch_id
    ).order_by(models.MoistureRecord.record_time).all()

def get_curl_records(db: Session, batch_id: int):
    return db.query(models.CurlRecord).filter(
        models.CurlRecord.batch_id == batch_id
    ).order_by(models.CurlRecord.record_time).all()

def get_all_pending_equalizations(db: Session):
    return db.query(models.Batch).filter(
        models.Batch.status == "pending_equalization"
    ).order_by(models.Batch.updated_at.desc()).all()

def confirm_equalization(db: Session, batch_id: int, confirm_data: schemas.LeafEqualizationConfirm):
    batch = get_batch(db, batch_id)
    if not batch or batch.status != "pending_equalization":
        return None

    equalization = batch.equalization
    if equalization:
        equalization.is_confirmed = True
        equalization.confirmed_by = confirm_data.confirmed_by
        equalization.confirmed_at = datetime.now()
        equalization.notes = confirm_data.notes

    batch.status = "ready_for_rolling"
    batch.updated_at = datetime.now()
    db.commit()
    db.refresh(batch)
    return batch

def calculate_withering_hours(batch: models.Batch) -> float:
    now = datetime.now()
    delta = now - batch.withering_start_time
    return round(delta.total_seconds() / 3600, 2)

def get_latest_moisture_diff(batch: models.Batch) -> Optional[float]:
    if not batch.moisture_records:
        return None
    latest = max(batch.moisture_records, key=lambda r: r.record_time)
    return round(abs(latest.upper_moisture - latest.lower_moisture), 2)

def get_last_curl_percentages(batch: models.Batch, count: int = 2) -> list:
    sorted_records = sorted(batch.curl_records, key=lambda r: r.record_time, reverse=True)
    return [round(r.curl_percentage, 2) for r in sorted_records[:count]]

def is_target_withering_reached(batch: models.Batch) -> bool:
    return calculate_withering_hours(batch) >= batch.target_withering_hours

def check_needs_equalization(batch: models.Batch) -> Tuple[bool, str]:
    if batch.status in ["rolling", "completed"]:
        return False, "批次已进入揉捻或已完成"

    if not is_target_withering_reached(batch):
        return False, "尚未达到目标萎凋时长"

    moisture_diff = get_latest_moisture_diff(batch)
    if moisture_diff is None:
        return False, "缺少含水率记录"

    if moisture_diff <= MOISTURE_DIFF_THRESHOLD:
        return False, f"含水率差 {moisture_diff}% 在允许范围内（≤{MOISTURE_DIFF_THRESHOLD}%）"

    last_curls = get_last_curl_percentages(batch, CURL_CONSECUTIVE_COUNT)
    if len(last_curls) < CURL_CONSECUTIVE_COUNT:
        return False, f"需要至少 {CURL_CONSECUTIVE_COUNT} 次叶缘卷曲度记录"

    all_below_threshold = all(c < CURL_PERCENTAGE_THRESHOLD for c in last_curls)
    if not all_below_threshold:
        return False, f"连续 {CURL_CONSECUTIVE_COUNT} 次卷曲度未全部低于 {CURL_PERCENTAGE_THRESHOLD}%"

    reason = (f"已达目标萎凋时长，含水率差 {moisture_diff}% 超过阈值 "
              f"（{MOISTURE_DIFF_THRESHOLD}%），且连续 {CURL_CONSECUTIVE_COUNT} 次 "
              f"叶缘卷曲度 [{', '.join(map(str, last_curls))}]% 均低于 {CURL_PERCENTAGE_THRESHOLD}%")
    return True, reason

def check_and_update_batch_status(db: Session, batch: models.Batch):
    needs_eq, reason = check_needs_equalization(batch)
    target_reached = is_target_withering_reached(batch)

    if needs_eq and batch.status not in ["pending_equalization", "rolling", "completed"]:
        batch.status = "pending_equalization"

        if not batch.equalization:
            equalization = models.LeafEqualization(
                batch_id=batch.id,
                triggered_at=datetime.now(),
                trigger_reason=reason
            )
            db.add(equalization)

    elif not needs_eq and target_reached and batch.status in ["withering", "pending_equalization"]:
        if batch.status == "pending_equalization":
            if batch.equalization and not batch.equalization.is_confirmed:
                batch.equalization.trigger_reason = reason + "（条件已变化，可正常放行）"
                batch.equalization.is_confirmed = True
                batch.equalization.confirmed_by = "系统自动放行"
                batch.equalization.confirmed_at = datetime.now()

        batch.status = "ready_for_rolling"

def enrich_batch_status(db: Session, batch: models.Batch) -> schemas.Batch:
    check_and_update_batch_status(db, batch)
    db.commit()
    db.refresh(batch)

    batch.moisture_diff = get_latest_moisture_diff(batch)
    batch.withering_hours = calculate_withering_hours(batch)
    last_curls = get_last_curl_percentages(batch, 1)
    batch.last_curl = last_curls[0] if last_curls else None
    batch.is_target_reached = is_target_withering_reached(batch)
    needs_eq, _ = check_needs_equalization(batch)
    batch.needs_equalization = needs_eq
    return batch

def get_batch_status_check(db: Session, batch_id: int) -> schemas.BatchStatusCheck:
    batch = get_batch(db, batch_id)
    if not batch:
        return None

    check_and_update_batch_status(db, batch)
    db.commit()
    db.refresh(batch)

    needs_eq, reason = check_needs_equalization(batch)
    last_two_curls = get_last_curl_percentages(batch, 2)
    moisture_diff = get_latest_moisture_diff(batch) or 0.0

    can_start_rolling = batch.status == "ready_for_rolling"

    return schemas.BatchStatusCheck(
        batch_id=batch_id,
        status=batch.status,
        is_target_reached=is_target_withering_reached(batch),
        moisture_diff=moisture_diff,
        last_two_curls=last_two_curls,
        needs_equalization=needs_eq,
        reason=reason,
        can_start_rolling=can_start_rolling
    )

def record_rolling_start(db: Session, batch_id: int):
    batch = get_batch(db, batch_id)
    if not batch:
        return None

    status_check = get_batch_status_check(db, batch_id)
    if not status_check.can_start_rolling:
        raise ValueError(status_check.reason)

    batch.status = "rolling"
    batch.updated_at = datetime.now()
    db.commit()
    db.refresh(batch)
    return batch
