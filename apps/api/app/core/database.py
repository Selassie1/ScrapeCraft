"""
Database configuration and models for ScrapeCraft API
Simple SQLite implementation without SQLAlchemy
"""

import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

from app.core.config import settings

# Simple SQLite database implementation
class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()
    
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_tables(self):
        """Initialize database tables."""
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    url TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP NULL,
                    error_message TEXT NULL,
                    max_pages INTEGER DEFAULT 100,
                    respect_robots BOOLEAN DEFAULT 1,
                    include_subdomains BOOLEAN DEFAULT 0,
                    total_pages INTEGER DEFAULT 0,
                    processed_pages INTEGER DEFAULT 0,
                    total_emails INTEGER DEFAULT 0
                );
                
                CREATE TABLE IF NOT EXISTS rows (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    extracted_data TEXT NOT NULL,  -- JSON string
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (job_id) REFERENCES jobs (id)
                );
                
                CREATE TABLE IF NOT EXISTS artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (job_id) REFERENCES jobs (id)
                );
                
                CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
                CREATE INDEX IF NOT EXISTS idx_rows_job_id ON rows(job_id);
                CREATE INDEX IF NOT EXISTS idx_artifacts_job_id ON artifacts(job_id);
            """)
    
    # Job operations
    def create_job(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new job."""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO jobs (id, url, status, max_pages, respect_robots, include_subdomains)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                job_data["id"],
                job_data["url"],
                job_data.get("status", "pending"),
                job_data.get("max_pages", 100),
                job_data.get("respect_robots", True),
                job_data.get("include_subdomains", False)
            ))
            return self.get_job(job_data["id"])
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get a job by ID."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def list_jobs(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """List jobs with pagination."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM jobs 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            """, (limit, offset))
            return [dict(row) for row in cursor.fetchall()]
    
    def update_job(self, job_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a job."""
        if not updates:
            return self.get_job(job_id)
        
        # Add updated_at timestamp
        updates["updated_at"] = datetime.utcnow().isoformat()
        
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [job_id]
        
        with self._get_connection() as conn:
            conn.execute(f"UPDATE jobs SET {set_clause} WHERE id = ?", values)
            return self.get_job(job_id)
    
    def delete_job(self, job_id: str) -> bool:
        """Delete a job and its related data."""
        with self._get_connection() as conn:
            # Delete related rows and artifacts first
            conn.execute("DELETE FROM rows WHERE job_id = ?", (job_id,))
            conn.execute("DELETE FROM artifacts WHERE job_id = ?", (job_id,))
            # Delete job
            cursor = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            return cursor.rowcount > 0
    
    # Row operations
    def create_row(self, job_id: str, source_url: str, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new extracted data row."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO rows (job_id, source_url, extracted_data)
                VALUES (?, ?, ?)
            """, (job_id, source_url, json.dumps(extracted_data)))
            
            row_id = cursor.lastrowid
            cursor = conn.execute("SELECT * FROM rows WHERE id = ?", (row_id,))
            row = cursor.fetchone()
            result = dict(row)
            result["extracted_data"] = json.loads(result["extracted_data"])
            return result
    
    def get_job_rows(self, job_id: str, limit: int = 1000, offset: int = 0) -> List[Dict[str, Any]]:
        """Get rows for a job."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM rows 
                WHERE job_id = ? 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            """, (job_id, limit, offset))
            
            rows = []
            for row in cursor.fetchall():
                result = dict(row)
                result["extracted_data"] = json.loads(result["extracted_data"])
                rows.append(result)
            return rows
    
    # Artifact operations
    def create_artifact(self, artifact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new artifact."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO artifacts (job_id, file_type, file_path, file_size)
                VALUES (?, ?, ?, ?)
            """, (
                artifact_data["job_id"],
                artifact_data["file_type"],
                artifact_data["file_path"],
                artifact_data["file_size"]
            ))
            
            artifact_id = cursor.lastrowid
            cursor = conn.execute("SELECT * FROM artifacts WHERE id = ?", (artifact_id,))
            return dict(cursor.fetchone())
    
    def get_job_artifacts(self, job_id: str) -> List[Dict[str, Any]]:
        """Get artifacts for a job."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM artifacts WHERE job_id = ?", (job_id,))
            return [dict(row) for row in cursor.fetchall()]


# Initialize global database instance
db = Database("./data/scrapecraft.db")


def get_db():
    """Get database instance."""
    return db


def init_db():
    """Initialize database."""
    # Database is already initialized in the constructor
    pass