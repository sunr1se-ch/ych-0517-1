import sqlite3
conn = sqlite3.connect('./data/dianhong.db')
cursor = conn.cursor()

cursor.execute('SELECT id, batch_no, status, target_withering_hours, withering_start_time FROM batches WHERE batch_no = "DH-2026-002"')
batch = cursor.fetchone()
print('=== Batch DH-2026-002 ===')
print(f'ID: {batch[0]}, Status: {batch[2]}, Target: {batch[3]}h, Start: {batch[4]}')

cursor.execute('SELECT record_time, upper_moisture, lower_moisture FROM moisture_records WHERE batch_id = ? ORDER BY record_time', (batch[0],))
moisture = cursor.fetchall()
print(f'\n=== Moisture Records ({len(moisture)}) ===')
for m in moisture:
    diff = abs(m[1] - m[2])
    print(f'{m[0]}: upper={m[1]}, lower={m[2]}, diff={diff:.1f}')

cursor.execute('SELECT record_time, curl_percentage FROM curl_records WHERE batch_id = ? ORDER BY record_time', (batch[0],))
curls = cursor.fetchall()
print(f'\n=== Curl Records ({len(curls)}) ===')
for c in curls:
    print(f'{c[0]}: curl={c[1]}')

cursor.execute('SELECT triggered_at, trigger_reason, is_confirmed, confirmed_by FROM leaf_equalizations WHERE batch_id = ?', (batch[0],))
eq = cursor.fetchone()
if eq:
    print(f'\n=== Equalization ===')
    print(f'Triggered at: {eq[0]}')
    print(f'Trigger reason: {eq[1]}')
    print(f'Confirmed: {eq[2]}, by: {eq[3]}')

conn.close()
