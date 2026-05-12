import requests
from config import WC_URL, WC_KEY, WC_SECRET
import logging
import time

logger = logging.getLogger(__name__)

_product_cache = {"data": [], "last_fetch": 0}

def get_products(per_page=100, force_refresh=False):
    """Fetch all products with a 5-minute cache."""
    now = time.time()
    if not force_refresh and _product_cache["data"] and (now - _product_cache["last_fetch"] < 300):
        return _product_cache["data"]

    all_products = []
    page = 1

    while True:
        try:
            resp = requests.get(
                f"{WC_URL}/wp-json/wc/v3/products",
                params={
                    "consumer_key": WC_KEY,
                    "consumer_secret": WC_SECRET,
                    "per_page": per_page,
                    "page": page,
                    "status": "publish"
                },
                timeout=30
            )
            resp.raise_for_status()
            products = resp.json()
            if not products:
                break

            for p in products:
                college_name = extract_college_name(p)
                all_products.append({
                    "id": p["id"],
                    "name": p["name"],
                    "college_name": college_name,
                    "permalink": p.get("permalink", ""),
                    "date_modified": p.get("date_modified", "")
                })

            if len(products) < per_page:
                break
            page += 1

        except Exception as e:
            logger.error(f"Error fetching products page {page}: {e}")
            break

    logger.info(f"Fetched {len(all_products)} products from WooCommerce")
    _product_cache["data"] = all_products
    _product_cache["last_fetch"] = time.time()
    return all_products


def extract_college_name(product: dict) -> str:
    """Extract college name from 'select-school' or similar attributes."""
    for attr in product.get("attributes", []):
        slug = attr.get("slug", "").lower()
        name = attr.get("name", "").lower()
        
        # Broaden search to find school/college names
        targets = ["select-school", "school", "college", "university", "institution"]
        if any(t in slug or t in name for t in targets):
            options = attr.get("options", [])
            if options:
                val = options[0].strip()
                if val:
                    return val
                    
    logger.warning(f"Product {product.get('id')} ({product.get('name')}): No college/school attribute found.")
    return ""


def get_existing_review_ids(product_id: int) -> set:
    """Get all existing WooCommerce review IDs for a product to avoid duplicates."""
    ids = set()
    page = 1
    while True:
        try:
            resp = requests.get(
                f"{WC_URL}/wp-json/wc/v3/products/reviews",
                params={
                    "consumer_key": WC_KEY,
                    "consumer_secret": WC_SECRET,
                    "product": product_id,
                    "per_page": 100,
                    "page": page
                },
                timeout=30
            )
            resp.raise_for_status()
            reviews = resp.json()
            if not reviews:
                break
            for r in reviews:
                ids.add(r.get("reviewer_email", "") + "|" + r.get("review", "")[:50])
            if len(reviews) < 100:
                break
            page += 1
        except Exception as e:
            logger.error(f"Error fetching existing reviews: {e}")
            break
    return ids


def post_review(product_id: int, reviewer: str, email: str, review: str, rating: int) -> bool:
    """Post a single review to WooCommerce."""
    try:
        resp = requests.post(
            f"{WC_URL}/wp-json/wc/v3/products/reviews",
            json={
                "product_id": product_id,
                "reviewer": reviewer,
                "reviewer_email": email,
                "review": review,
                "rating": rating,
                "verified": False
            },
            params={
                "consumer_key": WC_KEY,
                "consumer_secret": WC_SECRET
            },
            timeout=15
        )
        return resp.status_code in (200, 201)
    except Exception as e:
        logger.error(f"Error posting review: {e}")
        return False
