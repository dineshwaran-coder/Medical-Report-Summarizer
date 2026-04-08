import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

class SummaryDatabase:
    def __init__(self, db_path: str = "summaries.db"):
        self.db_path = Path(__file__).parent / db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create summaries table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS summaries (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    document_type TEXT DEFAULT 'general',
                    patient_name TEXT,
                    patient_age TEXT,
                    patient_gender TEXT,
                    medications_count INTEGER DEFAULT 0,
                    diagnoses_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            ''')
            
            # Create medications table for detailed tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS medications (
                    id TEXT PRIMARY KEY,
                    summary_id TEXT NOT NULL,
                    medication_text TEXT NOT NULL,
                    dosage TEXT,
                    frequency_route TEXT,
                    line_number INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (summary_id) REFERENCES summaries (id) ON DELETE CASCADE
                )
            ''')
            
            # Create search index for better performance
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_summaries_created_at 
                ON summaries(created_at DESC)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_summaries_title 
                ON summaries(title)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_medications_summary_id 
                ON medications(summary_id)
            ''')
            
            conn.commit()
    
    def create_summary(self, title: str, content: str, document_type: str = "general",
                      patient_info: Optional[Dict[str, str]] = None,
                      medications: Optional[List[Dict[str, Any]]] = None,
                      diagnoses: Optional[List[str]] = None) -> str:
        """Create a new summary with related data."""
        summary_id = f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(title) % 10000}"
        now = datetime.now().isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Insert summary
            cursor.execute('''
                INSERT INTO summaries 
                (id, title, content, document_type, patient_name, patient_age, patient_gender,
                 medications_count, diagnoses_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                summary_id, title, content, document_type,
                patient_info.get('name') if patient_info else None,
                patient_info.get('age') if patient_info else None,
                patient_info.get('gender') if patient_info else None,
                len(medications) if medications else 0,
                len(diagnoses) if diagnoses else 0,
                now, now
            ))
            
            # Insert medications if provided
            if medications:
                for i, med in enumerate(medications):
                    med_id = f"med_{summary_id}_{i}"
                    cursor.execute('''
                        INSERT INTO medications 
                        (id, summary_id, medication_text, dosage, frequency_route, line_number, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        med_id, summary_id,
                        med.get('display_text', med.get('clean_text', '')),
                        med.get('dosage'),
                        med.get('frequency_route'),
                        med.get('line_number'),
                        now
                    ))
            
            conn.commit()
        
        return summary_id
    
    def get_summary(self, summary_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific summary with all related data."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get summary
            cursor.execute('SELECT * FROM summaries WHERE id = ?', (summary_id,))
            summary_row = cursor.fetchone()
            
            if not summary_row:
                return None
            
            # Get medications
            cursor.execute('SELECT * FROM medications WHERE summary_id = ? ORDER BY line_number', (summary_id,))
            medication_rows = cursor.fetchall()
            
            return {
                'id': summary_row['id'],
                'title': summary_row['title'],
                'content': summary_row['content'],
                'document_type': summary_row['document_type'],
                'patient_name': summary_row['patient_name'],
                'patient_age': summary_row['patient_age'],
                'patient_gender': summary_row['patient_gender'],
                'medications_count': summary_row['medications_count'],
                'diagnoses_count': summary_row['diagnoses_count'],
                'created_at': summary_row['created_at'],
                'updated_at': summary_row['updated_at'],
                'medications': [dict(med) for med in medication_rows]
            }
    
    def list_summaries(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List summaries with pagination."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, title, document_type, patient_name, patient_age, patient_gender,
                       medications_count, diagnoses_count, created_at, updated_at
                FROM summaries 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            ''', (limit, offset))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def search_summaries(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search summaries by title or content."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            search_pattern = f"%{query}%"
            cursor.execute('''
                SELECT id, title, document_type, patient_name, patient_age, patient_gender,
                       medications_count, diagnoses_count, created_at, updated_at
                FROM summaries 
                WHERE title LIKE ? OR content LIKE ? OR patient_name LIKE ?
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (search_pattern, search_pattern, search_pattern, limit))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def update_summary(self, summary_id: str, title: str = None, content: str = None) -> bool:
        """Update an existing summary."""
        if not title and not content:
            return False
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if title:
                updates.append("title = ?")
                params.append(title)
            
            if content:
                updates.append("content = ?")
                params.append(content)
            
            updates.append("updated_at = ?")
            params.append(datetime.now().isoformat())
            params.append(summary_id)
            
            cursor.execute(f'''
                UPDATE summaries 
                SET {", ".join(updates)}
                WHERE id = ?
            ''', params)
            
            return cursor.rowcount > 0
    
    def delete_summary(self, summary_id: str) -> bool:
        """Delete a summary and its related medications."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM medications WHERE summary_id = ?', (summary_id,))
            cursor.execute('DELETE FROM summaries WHERE id = ?', (summary_id,))
            
            return cursor.rowcount > 0
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Total summaries
            cursor.execute('SELECT COUNT(*) FROM summaries')
            total_summaries = cursor.fetchone()[0]
            
            # Summaries by document type
            cursor.execute('''
                SELECT document_type, COUNT(*) as count 
                FROM summaries 
                GROUP BY document_type
            ''')
            by_type = dict(cursor.fetchall())
            
            # Recent activity (last 7 days)
            cursor.execute('''
                SELECT COUNT(*) FROM summaries 
                WHERE created_at >= datetime('now', '-7 days')
            ''')
            recent_count = cursor.fetchone()[0]
            
            # Total medications
            cursor.execute('SELECT COUNT(*) FROM medications')
            total_medications = cursor.fetchone()[0]
            
            return {
                'total_summaries': total_summaries,
                'by_document_type': by_type,
                'recent_summaries': recent_count,
                'total_medications': total_medications
            }
    
    def export_summaries(self, format: str = "json") -> str:
        """Export all summaries in specified format."""
        summaries = self.list_summaries(limit=1000)  # Get all summaries
        
        if format.lower() == "json":
            return json.dumps(summaries, indent=2, default=str)
        elif format.lower() == "csv":
            import csv
            import io
            
            output = io.StringIO()
            if summaries:
                writer = csv.DictWriter(output, fieldnames=summaries[0].keys())
                writer.writeheader()
                writer.writerows(summaries)
            
            return output.getvalue()
        else:
            raise ValueError("Unsupported format. Use 'json' or 'csv'")

# Global database instance
summary_db = SummaryDatabase()
