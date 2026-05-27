import sqlite3
import os
from pathlib import Path
from typing import List, Dict, Any

# Always resolve the DB path relative to this file's location (src/),
# so it points to <project_root>/data/omnimind.db regardless of cwd.
_DEFAULT_DB_PATH = str(Path(__file__).parent.parent / "data" / "omnimind.db")

class Database:
    def __init__(self, db_path: str = _DEFAULT_DB_PATH):
        self.db_path = db_path
        self._ensure_dir()
        self._init_db()

    def _ensure_dir(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS threads (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    thread_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(thread_id) REFERENCES threads(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    fact TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id TEXT PRIMARY KEY,
                    thread_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    extracted_text TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(thread_id) REFERENCES threads(id) ON DELETE CASCADE
                )
            """)
            conn.commit()

    def get_threads(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM threads ORDER BY updated_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    def create_thread(self, thread_id: str, title: str, updated_at: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO threads (id, title, updated_at) VALUES (?, ?, ?)",
                (thread_id, title, updated_at)
            )
            conn.commit()

    def update_thread_timestamp(self, thread_id: str, updated_at: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE threads SET updated_at = ? WHERE id = ?",
                (updated_at, thread_id)
            )
            conn.commit()

    def get_messages(self, thread_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM messages WHERE thread_id = ? ORDER BY timestamp ASC", (thread_id,))
            return [dict(row) for row in cursor.fetchall()]

    def add_message(self, message_id: str, thread_id: str, role: str, content: str, timestamp: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO messages (id, thread_id, role, content, timestamp) VALUES (?, ?, ?, ?, ?)",
                (message_id, thread_id, role, content, timestamp)
            )
            conn.commit()

    def get_all_memories(self) -> List[str]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT fact FROM memories ORDER BY created_at ASC")
            return [row["fact"] for row in cursor.fetchall()]

    def add_memory(self, memory_id: str, fact: str, created_at: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO memories (id, fact, created_at) VALUES (?, ?, ?)",
                (memory_id, fact, created_at)
            )
            conn.commit()

    def add_file(self, file_id: str, thread_id: str, filename: str, file_path: str, content_type: str, extracted_text: str, created_at: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO files (id, thread_id, filename, file_path, content_type, extracted_text, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (file_id, thread_id, filename, file_path, content_type, extracted_text, created_at)
            )
            conn.commit()

    def get_files_for_thread(self, thread_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM files WHERE thread_id = ? ORDER BY created_at ASC", (thread_id,))
            return [dict(row) for row in cursor.fetchall()]
