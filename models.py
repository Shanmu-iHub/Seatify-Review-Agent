from sqlalchemy import Column, Integer, String, DateTime, Text
from database import Base
from datetime import datetime

class SyncLog(Base):
    __tablename__ = "sync_logs"
    id = Column(Integer, primary_key=True, index=True)
    synced_at = Column(DateTime, default=datetime.utcnow)
    products_checked = Column(Integer, default=0)
    reviews_added = Column(Integer, default=0)
    status = Column(String(200))

class ReviewRecord(Base):
    __tablename__ = "review_records"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, index=True)
    college_name = Column(String(300))
    reviewer_name = Column(String(200))
    review_text = Column(Text)
    rating = Column(Integer)
    source = Column(String(100))   # shiksha / collegedunia / etc
    source_review_id = Column(String(200), unique=True)  # for dedup
    source_url = Column(Text, nullable=True)
    review_date = Column(DateTime, nullable=True)  # Original review date from source
    added_at = Column(DateTime, default=datetime.utcnow)
