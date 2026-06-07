import sqlite3
import shutil
from datetime import datetime, timedelta

conn = sqlite3.connect('./data/dianhong.db')
cursor = conn.cursor()

# Get batch id
cursor.execute('SELECT id FROM batches WHERE batch_no = "DH-2026-002"')
batch_id = cursor.fetchone()[0]

# Reset withering start time to 12 hours ago
start_time = (datetime.now() - timedelta(hours=12)).isoformat()

# Reset batch
cursor.execute('''
    UPDATE batches 
    SET status = 'pending_equalization',
        withering_start_time = ?,
        updated_at = ?
    WHERE id = ?
''', (start_time, datetime.now().isoformat(), batch_id))

# Delete the extra curl records we added in previous tests
# Keep only the original 2 records
cursor.execute('''
    DELETE FROM curl_records 
    WHERE batch_id = ? 
    AND id NOT IN (
        SELECT id FROM curl_records 
        WHERE batch_id = ? 
        ORDER BY record_time ASC 
        LIMIT 2
    )
''', (batch_id, batch_id))

# Reset equalization
cursor.execute('''
    UPDATE leaf_equalizations 
    SET is_confirmed = 0,
        confirmed_by = '',
        confirmed_at = NULL,
        trigger_reason = '已达目标萎凋时长，含水率差 10.5% 超过阈值（7%），且连续 2 次叶缘卷曲度 [56.5, 55.0]% 均低于 58%'
    WHERE batch_id = ?
''', (batch_id,))

conn.commit()

# Copy to backend/data
shutil.copy('./data/dianhong.db', './backend/data/dianhong.db')

# Verify
cursor.execute('SELECT COUNT(*) FROM curl_records WHERE batch_id = ?', (batch_id,))
curl_count = cursor.fetchone()[0]
cursor.execute('SELECT status FROM batches WHERE id = ?', (batch_id,))
status = cursor.fetchone()[0]
print(f'Reset complete:')
print(f'  Status: {status}')
print(f'  Curl records: {curl_count} (should be 2)')

conn.close()
