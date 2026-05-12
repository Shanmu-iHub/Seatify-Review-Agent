from fastapi import FastAPI, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
import uvicorn
from datetime import datetime
from database import init_db
from woocommerce_client import get_products
from review_scraper import scrape_reviews_for_college
from review_poster import post_reviews_to_product
from models import SyncLog
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="College Review Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

scheduler = BackgroundScheduler()

@app.on_event("startup")
def startup():
    init_db()
    scheduler.add_job(run_sync_job, "interval", hours=1, id="review_sync")
    scheduler.start()
    logger.info("Scheduler started — syncing every 1 hour")

@app.on_event("shutdown")
def shutdown():
    scheduler.shutdown()

def run_sync_job():
    logger.info(f"[{datetime.now()}] Starting review sync job...")
    from database import SessionLocal
    db = SessionLocal()
    try:
        products = get_products()
        total_added = 0
        for product in products:
            college_name = product.get("college_name")
            product_id = product.get("id")
            if not college_name:
                continue
            reviews = scrape_reviews_for_college(college_name)
            added = post_reviews_to_product(product_id, college_name, reviews, db)
            total_added += added
            logger.info(f"  Product {product_id} ({college_name}): +{added} reviews")

        log = SyncLog(
            synced_at=datetime.utcnow(),
            products_checked=len(products),
            reviews_added=total_added,
            status="success"
        )
        db.add(log)
        db.commit()
        logger.info(f"Sync done. {total_added} new reviews added.")
    except Exception as e:
        log = SyncLog(
            synced_at=datetime.utcnow(),
            products_checked=0,
            reviews_added=0,
            status=f"error: {str(e)}"
        )
        db.add(log)
        db.commit()
        logger.error(f"Sync failed: {e}")
    finally:
        db.close()

# ── API Routes ──────────────────────────────────────────────

@app.get("/api/status")
def status():
    return {"status": "running", "time": datetime.utcnow()}

@app.get("/api/products")
def list_products():
    products = get_products()
    return {"products": products, "total": len(products)}

@app.get("/api/logs")
def get_logs():
    from database import SessionLocal
    db = SessionLocal()
    logs = db.query(SyncLog).order_by(SyncLog.id.desc()).limit(50).all()
    db.close()
    return {"logs": [
        {
            "id": l.id,
            "synced_at": l.synced_at,
            "products_checked": l.products_checked,
            "reviews_added": l.reviews_added,
            "status": l.status
        } for l in logs
    ]}

@app.post("/api/sync/now")
def trigger_sync_now(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_sync_job)
    return {"message": "Sync triggered manually"}

@app.post("/api/sync/product/{product_id}")
def sync_specific_product(product_id: int):
    # We need to find the college name for this product
    products = get_products()
    target = next((p for p in products if p["id"] == product_id), None)
    
    if not target:
        return JSONResponse(content={"error": "Product not found"}, status_code=404)
        
    college_name = target.get("college_name")
    if not college_name:
        return JSONResponse(
            content={"error": f"No college name found for '{target['name']}'. Please check product attributes."},
            status_code=400
        )
        
    added = run_single_sync_result(product_id, college_name)
    if added > 0:
        return {"message": f"Successfully added {added} reviews for {college_name}!", "added": added, "status": "success"}
    else:
        return {"message": f"No new reviews found for {college_name} (already synced or no data found)", "added": 0, "status": "info"}

def run_single_sync_result(product_id: int, college_name: str) -> int:
    logger.info(f"Manual sync triggered for: {college_name} (ID: {product_id})")
    from database import SessionLocal
    db = SessionLocal()
    added = 0
    try:
        reviews = scrape_reviews_for_college(college_name)
        # Limit to 10 for this manual action as requested
        added = post_reviews_to_product(product_id, college_name, reviews[:10], db)
        
        log = SyncLog(
            synced_at=datetime.utcnow(),
            products_checked=1,
            reviews_added=added,
            status=f"success (manual: {college_name})"
        )
        db.add(log)
        db.commit()
        logger.info(f"Manual sync done for {college_name}: {added} reviews added.")
    except Exception as e:
        logger.error(f"Manual sync failed for {college_name}: {e}")
    finally:
        db.close()
    return added

@app.get("/api/reviews/{product_id}")
def get_product_reviews(product_id: int):
    from database import SessionLocal
    from models import ReviewRecord
    db = SessionLocal()
    reviews = db.query(ReviewRecord).filter(ReviewRecord.product_id == product_id).all()
    db.close()
    return {"reviews": [
        {
            "id": r.id,
            "reviewer": r.reviewer_name,
            "review": r.review_text,
            "rating": r.rating,
            "source": r.source,
            "source_url": r.source_url,
            "review_date": r.review_date.isoformat() if r.review_date else None,
            "added_at": r.added_at.isoformat() if r.added_at else None
        } for r in reviews
    ]}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
