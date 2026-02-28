import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "database", "comments.db")

def init_db():
    """Initialize the SQLite database and create the comments table if it doesn't exist."""
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS comments (
        comment_id TEXT PRIMARY KEY,
        video_id TEXT,
        original_text TEXT,
        generated_reply TEXT,
        final_reply TEXT,
        status TEXT,
        created_at TEXT,
        updated_at TEXT
    )
    ''')
    
    # Check for missing columns and add them if necessary
    cursor.execute("PRAGMA table_info(comments)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if "approval_type" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN approval_type TEXT")
    
    if "approved_at" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN approved_at TEXT")

    if "author_name" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN author_name TEXT")
        
    if "published_at" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN published_at TEXT")

    if "intent" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN intent TEXT")

    if "language" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN language TEXT")

    if "meaning" not in columns:
        cursor.execute("ALTER TABLE comments ADD COLUMN meaning TEXT")
    
    conn.commit()
    conn.close()

def add_comment(comment_id, video_id, text, author_name=None, published_at=None, status='pending'):
    """Add a new comment to the database. Skips if comment_id already exists."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    try:
        cursor.execute('''
        INSERT INTO comments (comment_id, video_id, original_text, status, created_at, updated_at, author_name, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (comment_id, video_id, text, status, now, now, author_name, published_at))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        # Comment already exists - skip it
        return False
    finally:
        conn.close()

def get_pending_comments():
    """Fetch all comments with 'pending' status."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM comments WHERE status = 'pending' ORDER BY created_at ASC")
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def update_comment_status(comment_id, status, generated_reply=None, final_reply=None, approval_type=None, approved_at=None, intent=None, language=None, meaning=None):
    """Update the status and replies of a comment."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    
    # Build dynamic UPDATE query
    params = [status, now]
    updates = ["status = ?", "updated_at = ?"]
    
    if generated_reply is not None:
        updates.append("generated_reply = ?")
        params.append(generated_reply)
    
    if final_reply is not None:
        updates.append("final_reply = ?")
        params.append(final_reply)
        
    if approval_type is not None:
        updates.append("approval_type = ?")
        params.append(approval_type)
        
    if approved_at is not None:
        updates.append("approved_at = ?")
        params.append(approved_at)

    if intent is not None:
        updates.append("intent = ?")
        params.append(intent)

    if language is not None:
        updates.append("language = ?")
        params.append(language)

    if meaning is not None:
        updates.append("meaning = ?")
        params.append(meaning)
    
    params.append(comment_id)
    query = f"UPDATE comments SET {', '.join(updates)} WHERE comment_id = ?"
    
    cursor.execute(query, tuple(params))
        
    conn.commit()
    conn.close()

def get_moderator_metrics():
    """Calculate and return performance metrics from the database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    metrics = {}
    
    # 1. Total Processed Comments
    cursor.execute("SELECT COUNT(*) FROM comments WHERE status IN ('replied', 'rejected')")
    total_processed = cursor.fetchone()[0]
    metrics['total_processed'] = total_processed
    
    # 2. Total Replied
    cursor.execute("SELECT COUNT(*) FROM comments WHERE status = 'replied'")
    total_replied = cursor.fetchone()[0]
    
    # AI Acceptance Rate & Human Edit Rate
    if total_replied > 0:
        cursor.execute("SELECT COUNT(*) FROM comments WHERE approval_type = 'AUTO_APPROVED'")
        auto_approved = cursor.fetchone()[0]
        metrics['ai_acceptance_rate'] = (auto_approved / total_replied) * 100
        
        cursor.execute("SELECT COUNT(*) FROM comments WHERE approval_type = 'HUMAN_EDITED'")
        human_edited = cursor.fetchone()[0]
        metrics['human_edit_rate'] = (human_edited / total_replied) * 100
    else:
        metrics['ai_acceptance_rate'] = 0
        metrics['human_edit_rate'] = 0
        
    # 3. Rejection Rate
    if total_processed > 0:
        cursor.execute("SELECT COUNT(*) FROM comments WHERE approval_type = 'REJECTED'")
        rejected = cursor.fetchone()[0]
        metrics['rejection_rate'] = (rejected / total_processed) * 100
    else:
        metrics['rejection_rate'] = 0
        
    # 4. Average Response Time (minutes)
    cursor.execute('''
        SELECT AVG((julianday(approved_at) - julianday(created_at)) * 24 * 60)
        FROM comments 
        WHERE approved_at IS NOT NULL AND created_at IS NOT NULL
    ''')
    avg_time = cursor.fetchone()[0]
    metrics['avg_response_time'] = round(avg_time, 2) if avg_time else 0
    
    # 5. Daily Comment Volume
    cursor.execute('''
        SELECT DATE(created_at) as date, COUNT(*) as count 
        FROM comments 
        GROUP BY DATE(created_at)
        ORDER BY date DESC
        LIMIT 7
    ''')
    metrics['daily_volume'] = [dict(row) for row in cursor.fetchall()]

    # 6. Comments Today
    cursor.execute("SELECT COUNT(*) FROM comments WHERE DATE(approved_at) = DATE('now')")
    metrics['comments_today'] = cursor.fetchone()[0]
    
    conn.close()
    return metrics

def comment_exists(comment_id):
    """Check if a comment already exists in the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT 1 FROM comments WHERE comment_id = ?", (comment_id,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists
