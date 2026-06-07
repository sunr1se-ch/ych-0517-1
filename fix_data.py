import sqlite3

conn = sqlite3.connect('./data/dianhong.db')
cursor = conn.cursor()

# Check the current state
cursor.execute('SELECT id, batch_no, status FROM batches WHERE batch_no = "DH-2026-002"')
batch = cursor.fetchone()
print('Before fix:')
print(f'Batch: {batch}')

cursor.execute('SELECT id, batch_id, is_confirmed, confirmed_by FROM leaf_equalizations WHERE batch_id = ?', (batch[0],))
eq = cursor.fetchone()
print(f'Equalization: {eq}')

# Fix: set confirmed_by to empty string instead of NULL
cursor.execute('''
    UPDATE leaf_equalizations 
    SET confirmed_by = ''
    WHERE batch_id = ? AND confirmed_by IS NULL
''', (batch[0],))

conn.commit()

# Also copy to backend/data
import shutil
shutil.copy('./data/dianhong.db', './backend/data/dianhong.db')

# Verify
cursor.execute('SELECT id, batch_id, is_confirmed, confirmed_by FROM leaf_equalizations WHERE batch_id = ?', (batch[0],))
eq = cursor.fetchone()
print('After fix:')
print(f'Equalization: {eq}')

conn.close()
print('Data fixed!')
