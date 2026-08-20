"""Migrate existing SQLite database to add new columns for User model"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'rescate_venezuela.db')

if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
c = conn.cursor()

# Check existing columns
c.execute('PRAGMA table_info(users)')
cols = {col[1] for col in c.fetchall()}
print(f"Current columns: {sorted(cols)}")

# Columns to add
new_columns = {
    'google_id': 'VARCHAR(100)',
    'auth_provider': 'VARCHAR(20) DEFAULT "telegram"',
    'avatar_url': 'VARCHAR(500)',
    'role': 'VARCHAR(20) DEFAULT "reporter"',
    'is_active': 'BOOLEAN DEFAULT 1',
    'location_lat': 'FLOAT',
    'location_lng': 'FLOAT',
    'last_seen': 'DATETIME',
    'updated_at': 'DATETIME',
}

for col_name, col_type in new_columns.items():
    if col_name not in cols:
        try:
            c.execute(f'ALTER TABLE users ADD COLUMN {col_name} {col_type}')
            print(f"  + Added column: {col_name}")
        except Exception as e:
            print(f"  ! Error adding {col_name}: {e}")
    else:
        print(f"  - Already exists: {col_name}")

# Also check other tables for created_by column
tables = ['missing_persons', 'damage_reports', 'volunteers', 'habitability_inspections',
          'collection_centers', 'supplies', 'donations', 'food_centers', 'shelters',
          'patients', 'pets', 'logistics', 'medical_support']

for table in tables:
    c.execute(f'PRAGMA table_info({table})')
    table_cols = {col[1] for col in c.fetchall()}
    if 'created_by' not in table_cols:
        try:
            c.execute(f'ALTER TABLE {table} ADD COLUMN created_by INTEGER REFERENCES users(id)')
            print(f"  + Added created_by to {table}")
        except Exception as e:
            print(f"  ! Error adding created_by to {table}: {e}")

conn.commit()
conn.close()
print("\nMigration complete!")