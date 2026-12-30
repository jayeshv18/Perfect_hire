import os
import sqlite3


def migrate():
    # Path to the database
    db_path = "/home/jay/Desktop/resume_job_platform/data/app.db"
    
    if not os.path.exists(db_path):
        print("Database not found, skipping migration.")
        return
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("Finding duplicate RequirementMatch rows...")
    
    # We want to keep the most recent match_id per (candidate_id, batch_id, requirement_id)
    # Since we can just group by and select max(created_at), but match_id is a UUID.
    cursor.execute("""
        SELECT candidate_id, batch_id, requirement_id, count(*) as c
        FROM requirement_matches
        GROUP BY candidate_id, batch_id, requirement_id
        HAVING count(*) > 1
    """)
    duplicates = cursor.fetchall()
    print(f"Found {len(duplicates)} sets of duplicates.")
    
    for row in duplicates:
        candidate_id, batch_id, requirement_id, count = row
        print(f"Resolving duplicate for candidate {candidate_id}, req {requirement_id} ({count} rows)")
        
        # Get all match_ids for this group ordered by created_at desc
        cursor.execute("""
            SELECT match_id FROM requirement_matches
            WHERE candidate_id = ? AND batch_id = ? AND requirement_id = ?
            ORDER BY created_at DESC
        """, (candidate_id, batch_id, requirement_id))
        match_ids = [r[0] for r in cursor.fetchall()]
        
        # Keep the first one, delete the rest
        keep_id = match_ids[0]
        delete_ids = match_ids[1:]
        
        print(f"  Keeping: {keep_id}")
        for d_id in delete_ids:
            print(f"  Deleting: {d_id}")
            cursor.execute("DELETE FROM requirement_matches WHERE match_id = ?", (d_id,))
            
    conn.commit()
    
    print("Creating UNIQUE index...")
    try:
        # Instead of table constraint, we use a unique index for sqlite
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_requirement_match ON requirement_matches (candidate_id, batch_id, requirement_id)")
        print("UNIQUE index created successfully.")
    except Exception as e:
        print(f"Failed to create unique index: {e}")
        
    conn.commit()
    conn.close()
    
if __name__ == "__main__":
    migrate()
