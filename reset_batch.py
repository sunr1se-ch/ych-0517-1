import sqlite3
from datetime import datetime, timedelta

conn = sqlite3.connect('./data/dianhong.db')
cursor = conn.cursor()

# Reset DH-2026-002 to pending_equalization but NOT confirmed
# Set withering start time so that it's already reached target (10h)
# We want it to be in pending_equalization but NOT confirmed

# First, set the batch status back to pending_equalization
# And set withering start to 12 hours ago so it's over 10h target
start_time = (datetime.now() - timedelta(hours=12)).isoformat()

cursor.execute('''
    UPDATE batches 
    SET status = 'pending_equalization',
        withering_start_time = ?,
        updated_at = ?
    WHERE batch_no = 'DH-2026-002'
''', (start_time, datetime.now().isoformat()))

# Update equalization to NOT confirmed
cursor.execute('''
    UPDATE leaf_equalizations 
    SET is_confirmed = 0,
        confirmed_by = NULL,
        confirmed_at = NULL,
        trigger_reason = '已达目标萎凋时长，含水率差 10.5% 超过阈值（7%），且连续 2 次叶缘卷曲度 [56.5, 55.0]% 均低于 58%'
    WHERE batch_id = (SELECT id FROM batches WHERE batch_no = 'DH-2026-002')
''')

conn.commit()

# Verify
cursor.execute('SELECT id, batch_no, status FROM batches WHERE batch_no = "DH-2026-002"')
batch = cursor.fetchone()
print(f'Batch: {batch[1]}, Status: {batch[2]}')

cursor.execute('SELECT is_confirmed, trigger_reason FROM leaf_equalizations WHERE batch_id = ?', (batch[0],))
eq = cursor.fetchone()
print(f'Equalization confirmed: {eq[0]}, Reason: {eq[1][:80]}...')

conn.close()
print('Batch reset complete!')
