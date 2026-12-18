import os
import re
import sqlite3

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

db_paths = ['docutrace.db', '../docutrace.db']
for db_path in db_paths:
    if os.path.exists(db_path):
        print(f"\n=== Database Inspection: {db_path} ===")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]
        print("Tables:", tables)
        for t in tables:
            if not IDENTIFIER_RE.fullmatch(t):
                print(f"  [SKIP] Unsafe table identifier: {t!r}")
                continue
            quoted_table = '"' + t.replace('"', '""') + '"'
            cursor.execute(f"SELECT count(*) FROM {quoted_table}")
            cnt = cursor.fetchone()[0]
            print(f"  {t}: {cnt} records")
            cursor.execute(f"SELECT * FROM {quoted_table} LIMIT 2")
            sample = cursor.fetchall()
            print(f"    Sample: {sample}")
        conn.close()
