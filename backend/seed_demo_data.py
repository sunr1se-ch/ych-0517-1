from datetime import datetime, timedelta
from app.database import SessionLocal
from app import models, crud, schemas

def seed_demo_data():
    db = SessionLocal()
    try:
        existing = db.query(models.Batch).first()
        if existing:
            print("数据库已有数据，跳过演示数据插入")
            return

        now = datetime.now()

        demo_batches = [
            {
                "batch_no": "DH-2026-001",
                "tea_variety": "凤庆大叶种",
                "fresh_leaf_weight": 250.0,
                "target_withering_hours": 8.0,
                "withering_start_time": now - timedelta(hours=10),
                "status": "withering",
                "remarks": "一级鲜叶，晴天采摘"
            },
            {
                "batch_no": "DH-2026-002",
                "tea_variety": "勐库大叶种",
                "fresh_leaf_weight": 300.0,
                "target_withering_hours": 10.0,
                "withering_start_time": now - timedelta(hours=12),
                "status": "pending_equalization",
                "remarks": "特级鲜叶，清晨采摘"
            },
            {
                "batch_no": "DH-2026-003",
                "tea_variety": "凤庆大叶种",
                "fresh_leaf_weight": 280.0,
                "target_withering_hours": 9.0,
                "withering_start_time": now - timedelta(hours=15),
                "status": "ready_for_rolling",
                "remarks": "匀叶完成，待揉捻"
            },
            {
                "batch_no": "DH-2026-004",
                "tea_variety": "勐海大叶种",
                "fresh_leaf_weight": 320.0,
                "target_withering_hours": 8.5,
                "withering_start_time": now - timedelta(hours=5),
                "status": "withering",
                "remarks": "二级鲜叶"
            },
            {
                "batch_no": "DH-2026-005",
                "tea_variety": "凤庆大叶种",
                "fresh_leaf_weight": 260.0,
                "target_withering_hours": 9.0,
                "withering_start_time": now - timedelta(hours=20),
                "status": "rolling",
                "remarks": "揉捻中"
            }
        ]

        created_batches = {}
        for batch_data in demo_batches:
            batch = models.Batch(**batch_data)
            db.add(batch)
            db.flush()
            created_batches[batch.batch_no] = batch

        for batch_no, batch in created_batches.items():
            hours_passed = (now - batch.withering_start_time).total_seconds() / 3600
            record_count = min(int(hours_passed), 12)

            base_upper = 72.0
            base_lower = 70.0
            for i in range(record_count):
                record_time = batch.withering_start_time + timedelta(hours=i + 1)
                decay = (i + 1) * 1.8

                if batch_no == "DH-2026-002":
                    upper_moisture = round(base_upper - decay, 1)
                    lower_moisture = round(base_lower - decay - 8.5, 1)
                elif batch_no == "DH-2026-003":
                    if i < record_count - 2:
                        upper_moisture = round(base_upper - decay, 1)
                        lower_moisture = round(base_lower - decay - 8.0, 1)
                    else:
                        upper_moisture = round(base_upper - decay, 1)
                        lower_moisture = round(base_lower - decay - 3.0, 1)
                elif batch_no == "DH-2026-005":
                    upper_moisture = round(base_upper - decay, 1)
                    lower_moisture = round(base_lower - decay - 2.0, 1)
                else:
                    upper_moisture = round(base_upper - decay, 1)
                    lower_moisture = round(base_lower - decay - 1.5, 1)

                moisture = models.MoistureRecord(
                    batch_id=batch.id,
                    record_time=record_time,
                    upper_moisture=max(upper_moisture, 30.0),
                    lower_moisture=max(lower_moisture, 30.0),
                    recorded_by="李师傅"
                )
                db.add(moisture)

        curl_data = {
            "DH-2026-001": [60.5, 62.0],
            "DH-2026-002": [55.0, 56.5],
            "DH-2026-003": [57.0, 54.5, 61.0],
            "DH-2026-005": [63.0, 65.0]
        }

        for batch_no, curls in curl_data.items():
            batch = created_batches[batch_no]
            for idx, curl in enumerate(curls):
                curl_record = models.CurlRecord(
                    batch_id=batch.id,
                    record_time=batch.withering_start_time + timedelta(hours=8 + idx * 1.5),
                    curl_percentage=curl,
                    sampled_by="王检验员"
                )
                db.add(curl_record)

        batch_002 = created_batches["DH-2026-002"]
        if batch_002.status == "pending_equalization":
            eq_reason = ("已达目标萎凋时长12小时，含水率差 8.5% 超过阈值（7%），"
                        "且连续 2 次叶缘卷曲度 [56.5, 55.0]% 均低于 58%")
            equalization = models.LeafEqualization(
                batch_id=batch_002.id,
                triggered_at=now - timedelta(hours=1),
                trigger_reason=eq_reason,
                is_confirmed=False
            )
            db.add(equalization)

        batch_003 = created_batches["DH-2026-003"]
        if batch_003.status == "ready_for_rolling":
            eq_reason = ("已达目标萎凋时长，含水率差曾达 8.0%，经匀叶处理后含水率差降至 3.0%，"
                        "连续 2 次叶缘卷曲度 [54.5, 57.0]% 曾低于 58%，最新抽检 61.0% 已达标")
            equalization = models.LeafEqualization(
                batch_id=batch_003.id,
                triggered_at=now - timedelta(hours=6),
                trigger_reason=eq_reason,
                is_confirmed=True,
                confirmed_by="张匀叶员",
                confirmed_at=now - timedelta(hours=3),
                notes="上下层翻拌均匀，静置1小时后重新检测合格"
            )
            db.add(equalization)

        db.commit()
        print(f"演示数据插入完成，共创建 {len(demo_batches)} 个批次")

    except Exception as e:
        db.rollback()
        print(f"插入演示数据失败: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_demo_data()
