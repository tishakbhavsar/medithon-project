"""
Insurance Database for Scraped and Parsed Data

Stores:
- Insurance plans (coverage, features, copay)
- Formulary drugs (drug name, category, tier, PA requirements)
- PDF documents (URL, download date, parse status)
- Scraping logs (success/failure tracking)
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Any
import os

class InsuranceDatabase:
    """SQLite database for insurance data"""
    
    def __init__(self, db_path: str = "data/insurance_data.db"):
        """Initialize database connection"""
        self.db_path = db_path
        
        # Create directory if needed
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # Connect and create tables
        # Allow access from multiple threads (uvicorn threadpool uses worker threads)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Access columns by name
        self.cursor = self.conn.cursor()
        
        self._create_tables()
    
    def _create_tables(self):
        """Create database schema"""
        
        # Insurance plans table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS insurance_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                insurer_name TEXT NOT NULL,
                plan_name TEXT NOT NULL,
                plan_url TEXT,
                annual_limit_inr INTEGER,
                copay_percentage REAL,
                network_hospitals INTEGER,
                features TEXT,  -- JSON array
                data_source TEXT,  -- 'scraped' or 'curated'
                scraped_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(insurer_name, plan_name)
            )
        """)
        
        # PDF documents table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS pdf_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER,
                pdf_url TEXT NOT NULL,
                pdf_local_path TEXT,
                pdf_type TEXT,  -- 'formulary', 'policy', 'brochure'
                file_size_bytes INTEGER,
                download_status TEXT,  -- 'pending', 'downloaded', 'failed'
                parse_status TEXT,  -- 'pending', 'parsed', 'failed'
                parse_method TEXT,  -- 'pdfplumber', 'pypdf2', 'ocr'
                drugs_extracted INTEGER DEFAULT 0,
                downloaded_at TIMESTAMP,
                parsed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (plan_id) REFERENCES insurance_plans(id),
                UNIQUE(pdf_url)
            )
        """)
        
        # Formulary drugs table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS formulary_drugs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pdf_id INTEGER,
                plan_id INTEGER,
                drug_name TEXT NOT NULL,
                category TEXT,
                covered BOOLEAN DEFAULT 1,
                prior_auth BOOLEAN DEFAULT 0,
                generic_covered BOOLEAN,
                tier INTEGER,
                restrictions TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (pdf_id) REFERENCES pdf_documents(id),
                FOREIGN KEY (plan_id) REFERENCES insurance_plans(id)
            )
        """)
        
        # Scraping logs table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS scraping_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                insurer_name TEXT NOT NULL,
                url TEXT NOT NULL,
                status TEXT,  -- 'success', 'failed', 'timeout', 'bot_detection'
                status_code INTEGER,
                error_message TEXT,
                data_extracted TEXT,  -- JSON summary
                duration_seconds REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_plans_insurer ON insurance_plans(insurer_name)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_drugs_plan ON formulary_drugs(plan_id)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_drugs_name ON formulary_drugs(drug_name)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_pdf_plan ON pdf_documents(plan_id)")
        
        self.conn.commit()
    
    def insert_insurance_plan(self, plan_data: Dict[str, Any]) -> int:
        """Insert or update insurance plan"""
        self.cursor.execute("""
            INSERT OR REPLACE INTO insurance_plans 
            (insurer_name, plan_name, plan_url, annual_limit_inr, copay_percentage,
             network_hospitals, features, data_source, scraped_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            plan_data.get('insurer_name'),
            plan_data.get('plan_name'),
            plan_data.get('plan_url'),
            plan_data.get('annual_limit_inr'),
            plan_data.get('copay_percentage'),
            plan_data.get('network_hospitals'),
            json.dumps(plan_data.get('features', [])),
            plan_data.get('data_source', 'curated'),
            plan_data.get('scraped_at', datetime.now().isoformat())
        ))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def insert_pdf_document(self, pdf_data: Dict[str, Any]) -> int:
        """Insert PDF document record"""
        self.cursor.execute("""
            INSERT OR REPLACE INTO pdf_documents 
            (plan_id, pdf_url, pdf_local_path, pdf_type, file_size_bytes,
             download_status, parse_status, downloaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            pdf_data.get('plan_id'),
            pdf_data.get('pdf_url'),
            pdf_data.get('pdf_local_path'),
            pdf_data.get('pdf_type', 'formulary'),
            pdf_data.get('file_size_bytes'),
            pdf_data.get('download_status', 'pending'),
            pdf_data.get('parse_status', 'pending'),
            pdf_data.get('downloaded_at')
        ))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def update_pdf_parse_status(self, pdf_id: int, status: str, 
                                parse_method: str = None, 
                                drugs_extracted: int = 0):
        """Update PDF parsing status"""
        self.cursor.execute("""
            UPDATE pdf_documents 
            SET parse_status = ?, parse_method = ?, drugs_extracted = ?, parsed_at = ?
            WHERE id = ?
        """, (status, parse_method, drugs_extracted, datetime.now().isoformat(), pdf_id))
        self.conn.commit()
    
    def insert_formulary_drugs(self, drugs: List[Dict[str, Any]], pdf_id: int, plan_id: int):
        """Insert multiple formulary drugs"""
        for drug in drugs:
            self.cursor.execute("""
                INSERT INTO formulary_drugs 
                (pdf_id, plan_id, drug_name, category, covered, prior_auth,
                 generic_covered, tier, restrictions, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pdf_id,
                plan_id,
                drug.get('drug_name'),
                drug.get('category'),
                drug.get('covered', True),
                drug.get('prior_auth', False),
                drug.get('generic_covered'),
                drug.get('tier'),
                drug.get('restrictions'),
                drug.get('notes')
            ))
        self.conn.commit()
    
    def log_scraping_attempt(self, log_data: Dict[str, Any]):
        """Log scraping attempt"""
        self.cursor.execute("""
            INSERT INTO scraping_logs 
            (insurer_name, url, status, status_code, error_message, 
             data_extracted, duration_seconds)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            log_data.get('insurer_name'),
            log_data.get('url'),
            log_data.get('status'),
            log_data.get('status_code'),
            log_data.get('error_message'),
            json.dumps(log_data.get('data_extracted', {})),
            log_data.get('duration_seconds')
        ))
        self.conn.commit()
    
    def get_plan_by_name(self, insurer_name: str, plan_name: str) -> Optional[Dict]:
        """Get insurance plan by name"""
        self.cursor.execute("""
            SELECT * FROM insurance_plans 
            WHERE insurer_name = ? AND plan_name = ?
        """, (insurer_name, plan_name))
        row = self.cursor.fetchone()
        return dict(row) if row else None
    
    def get_formulary_drugs(self, plan_id: int) -> List[Dict]:
        """Get all formulary drugs for a plan"""
        self.cursor.execute("""
            SELECT * FROM formulary_drugs 
            WHERE plan_id = ?
            ORDER BY drug_name
        """, (plan_id,))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_pdfs_for_plan(self, plan_id: int) -> List[Dict]:
        """Get all PDFs for a plan"""
        self.cursor.execute("""
            SELECT * FROM pdf_documents 
            WHERE plan_id = ?
            ORDER BY created_at DESC
        """, (plan_id,))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        stats = {}
        
        # Count plans
        self.cursor.execute("SELECT COUNT(*) as count FROM insurance_plans")
        stats['total_plans'] = self.cursor.fetchone()['count']
        
        # Count scraped vs curated
        self.cursor.execute("SELECT data_source, COUNT(*) as count FROM insurance_plans GROUP BY data_source")
        for row in self.cursor.fetchall():
            stats[f"{row['data_source']}_plans"] = row['count']
        
        # Count PDFs
        self.cursor.execute("SELECT COUNT(*) as count FROM pdf_documents")
        stats['total_pdfs'] = self.cursor.fetchone()['count']
        
        # Count parsed PDFs
        self.cursor.execute("SELECT parse_status, COUNT(*) as count FROM pdf_documents GROUP BY parse_status")
        for row in self.cursor.fetchall():
            stats[f"pdfs_{row['parse_status']}"] = row['count']
        
        # Count drugs
        self.cursor.execute("SELECT COUNT(*) as count FROM formulary_drugs")
        stats['total_drugs'] = self.cursor.fetchone()['count']
        
        # Count unique drugs
        self.cursor.execute("SELECT COUNT(DISTINCT drug_name) as count FROM formulary_drugs")
        stats['unique_drugs'] = self.cursor.fetchone()['count']
        
        # Scraping success rate
        self.cursor.execute("SELECT status, COUNT(*) as count FROM scraping_logs GROUP BY status")
        scraping_stats = {row['status']: row['count'] for row in self.cursor.fetchall()}
        stats['scraping_logs'] = scraping_stats
        
        return stats
    
    def search_drugs(self, drug_name: str) -> List[Dict]:
        """Search for drugs by name"""
        self.cursor.execute("""
            SELECT fd.*, ip.insurer_name, ip.plan_name
            FROM formulary_drugs fd
            JOIN insurance_plans ip ON fd.plan_id = ip.id
            WHERE fd.drug_name LIKE ?
            ORDER BY fd.drug_name
        """, (f"%{drug_name}%",))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_coverage_for_drug(self, drug_name: str) -> List[Dict]:
        """Get which insurance plans cover a specific drug"""
        self.cursor.execute("""
            SELECT 
                ip.insurer_name,
                ip.plan_name,
                ip.annual_limit_inr,
                fd.category,
                fd.tier,
                fd.prior_auth,
                fd.covered
            FROM formulary_drugs fd
            JOIN insurance_plans ip ON fd.plan_id = ip.id
            WHERE fd.drug_name = ?
            ORDER BY ip.annual_limit_inr DESC
        """, (drug_name,))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def close(self):
        """Close database connection"""
        self.conn.close()


if __name__ == "__main__":
    print("\n" + "="*60)
    print("Insurance Database Module")
    print("="*60)
    
    # Create database
    db = InsuranceDatabase("data/insurance_data.db")
    print("\n[OK] Database created: data/insurance_data.db")
    
    # Show schema
    print("\n>> Tables Created:")
    print("  1. insurance_plans - Plan details and coverage")
    print("  2. pdf_documents - Downloaded PDFs and parse status")
    print("  3. formulary_drugs - Extracted drug formularies")
    print("  4. scraping_logs - Scraping attempt tracking")
    
    # Insert sample data
    print("\n>> Inserting sample data...")
    
    plan_id = db.insert_insurance_plan({
        'insurer_name': 'HDFC Ergo',
        'plan_name': 'Optima Secure',
        'plan_url': 'https://www.hdfcergo.com/health-insurance/optima-secure',
        'annual_limit_inr': 5000000,
        'copay_percentage': 10.0,
        'network_hospitals': 12000,
        'features': ['No Room Rent Cap', 'Pre-existing covered after 2 years'],
        'data_source': 'scraped',
        'scraped_at': datetime.now().isoformat()
    })
    print(f"  [OK] Inserted plan (ID: {plan_id})")
    
    # Insert PDF
    pdf_id = db.insert_pdf_document({
        'plan_id': plan_id,
        'pdf_url': 'https://example.com/formulary.pdf',
        'pdf_local_path': 'data/pdfs/hdfc_formulary.pdf',
        'pdf_type': 'formulary',
        'file_size_bytes': 524288,
        'download_status': 'downloaded',
        'parse_status': 'parsed',
        'downloaded_at': datetime.now().isoformat()
    })
    print(f"  [OK] Inserted PDF (ID: {pdf_id})")
    
    # Insert drugs
    sample_drugs = [
        {'drug_name': 'Metformin', 'category': 'Diabetes', 'tier': 1, 'prior_auth': False},
        {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular', 'tier': 1, 'prior_auth': False},
        {'drug_name': 'Adalimumab', 'category': 'Immunology', 'tier': 4, 'prior_auth': True}
    ]
    db.insert_formulary_drugs(sample_drugs, pdf_id, plan_id)
    print(f"  [OK] Inserted {len(sample_drugs)} drugs")
    
    # Log scraping attempt
    db.log_scraping_attempt({
        'insurer_name': 'HDFC Ergo',
        'url': 'https://www.hdfcergo.com/health-insurance/optima-secure',
        'status': 'success',
        'status_code': 200,
        'data_extracted': {'coverage': 5000000, 'features': 10},
        'duration_seconds': 3.5
    })
    print("  [OK] Logged scraping attempt")
    
    # Show statistics
    print("\n>> Database Statistics:")
    stats = db.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Search drugs
    print("\n>> Search Example - 'Metformin':")
    results = db.search_drugs('Metformin')
    for drug in results:
        print(f"  - {drug['drug_name']} ({drug['category']}) - {drug['insurer_name']}")
    
    # Get coverage
    print("\n>> Coverage for 'Adalimumab':")
    coverage = db.get_coverage_for_drug('Adalimumab')
    for plan in coverage:
        pa_status = "PA Required" if plan['prior_auth'] else "No PA"
        print(f"  - {plan['insurer_name']} {plan['plan_name']}: Tier {plan['tier']}, {pa_status}")
    
    db.close()
    print("\n[OK] Database operations complete")
    print("="*60 + "\n")
