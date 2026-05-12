from woocommerce_client import post_review
from models import ReviewRecord
from sqlalchemy.orm import Session
import logging

logger = logging.getLogger(__name__)


def post_reviews_to_product(product_id: int, college_name: str, reviews: list, db: Session) -> int:
    """Post scraped reviews to WooCommerce, skipping duplicates."""
    added = 0

    for review in reviews:
        source_id = review.get("source_review_id", "")

        # ── Dedup check in local DB ──────────────────────────
        existing = db.query(ReviewRecord).filter(
            ReviewRecord.source_review_id == source_id
        ).first()

        if existing:
            logger.debug(f"Skipping duplicate review: {source_id}")
            continue

        # ── Post to WooCommerce ──────────────────────────────
        success = post_review(
            product_id=product_id,
            reviewer=review["reviewer"],
            email=review["email"],
            review=review["review"],
            rating=review["rating"]
        )

        # Always save to local DB (even if WooCommerce posting fails)
        from datetime import datetime
        review_date = review.get("review_date")
        if review_date and isinstance(review_date, str):
            # Convert string to datetime object
            try:
                review_date = datetime.fromisoformat(review_date.replace('Z', '+00:00'))
            except:
                review_date = None
        
        record = ReviewRecord(
            product_id=product_id,
            college_name=college_name,
            reviewer_name=review["reviewer"],
            review_text=review["review"],
            rating=review["rating"],
            source=review["source"],
            source_url=review.get("source_url"),
            source_review_id=source_id,
            review_date=review_date
        )
        db.add(record)
        db.commit()
        added += 1
        logger.info(f"  ✓ Saved review from {review['source']} for product {product_id}")
        
        if success:
            logger.info(f"  ✓ Also posted to WooCommerce")
        else:
            logger.warning(f"  ✗ Failed to post to WooCommerce (but saved locally)")

    return added
