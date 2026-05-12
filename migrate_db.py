#!/usr/bin/env python3
"""
Database migration script to add review_date column to review_records table.
"""

from sqlalchemy import create_engine, text
from database import DATABASE_URL
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_review_date_column():
    """Add review_date column to review_records table if it doesn't exist."""
    engine = create_engine(DATABASE_URL)
    
    try:
        with engine.connect() as conn:
            # Check if column already exists
            result = conn.execute(text("""
                PRAGMA table_info(review_records)
            """))
            
            columns = [row[1] for row in result]
            
            if 'review_date' not in columns:
                logger.info("Adding review_date column to review_records table...")
                conn.execute(text("""
                    ALTER TABLE review_records 
                    ADD COLUMN review_date DATETIME
                """))
                conn.commit()
                logger.info("✅ review_date column added successfully!")
            else:
                logger.info("review_date column already exists.")
                
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise
    finally:
        engine.dispose()

if __name__ == "__main__":
    migrate_review_date_column()
