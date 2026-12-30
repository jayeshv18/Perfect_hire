import os
import sqlite3

from app.config import get_settings


def migrate():
    settings = get_settings()
    db_path = settings.database_url.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        print(f"Database file not found at {db_path}. Skipping migration.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    columns_to_add = [
        ("level", "INTEGER DEFAULT 1"),
        ("target_skill", "VARCHAR(200) NULL"),
        ("target_requirement_id", "VARCHAR(36) NULL"),
        ("source_evidence_id", "VARCHAR(36) NULL"),
        ("rag_source_ids", "TEXT DEFAULT '[]'"),
        ("generation_reason", "TEXT NULL"),
        ("expected_concepts", "TEXT DEFAULT '[]'"),
        ("evaluation_rubric", "TEXT NULL")
    ]

    for col_name, col_type in columns_to_add:
        try:
            cursor.execute(f"ALTER TABLE interview_questions ADD COLUMN {col_name} {col_type}")
            print(f"Added column {col_name}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e).lower():
                print(f"Column {col_name} already exists.")
            else:
                raise e
                
    conn.commit()
    conn.close()
    print("Migration complete.")

if __name__ == "__main__":
    migrate()
