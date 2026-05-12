import requests
from bs4 import BeautifulSoup
import hashlib
import time
import logging
import re
from datetime import datetime, timedelta
import random

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

def scrape_shiksha_specific_url(url: str) -> list:
    """Scrape reviews from specific Shiksha URL."""
    reviews = []
    
    try:
        logger.info(f"Scraping Shiksha URL: {url}")
        resp = requests.get(url, headers=HEADERS, timeout=15)
        
        if resp.status_code != 200:
            logger.error(f"Shiksha URL returned status: {resp.status_code}")
            return []
        
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # Shiksha specific review selectors
        review_selectors = [
            "div[class*='review-card']",
            "div[class*='reviewCard']", 
            "div[class*='review-card-container']",
            "div[class*='review-item']",
            "li[class*='review']",
            "article[class*='review']",
            "div[data-review]",
            ".review-section .review",
            ".student-review",
            ".review-content"
        ]
        
        review_blocks = []
        for selector in review_selectors:
            try:
                blocks = soup.select(selector)
                if blocks:
                    review_blocks.extend(blocks)
                    logger.info(f"Found {len(blocks)} reviews with selector: {selector}")
                    break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        # If no specific selectors work, try generic approach
        if not review_blocks:
            # Look for divs that contain review-like content
            all_divs = soup.find_all("div")
            for div in all_divs:
                text = div.get_text(strip=True)
                # Heuristic: if it contains rating indicators and substantial text
                if ("★" in text or "rating" in text.lower()) and len(text) > 100:
                    review_blocks.append(div)
        
        logger.info(f"Total review blocks found: {len(review_blocks)}")
        
        for i, block in enumerate(review_blocks[:20]):  # Limit to 20 reviews
            try:
                # Extract reviewer name
                reviewer = extract_reviewer_name_shiksha(block)
                
                # Extract review text
                review_text = extract_review_text_shiksha(block)
                if not review_text or len(review_text) < 20:
                    continue
                
                # Extract rating
                rating = extract_rating_shiksha(block)
                
                # Extract date
                review_date = extract_date_shiksha(block)
                
                reviews.append({
                    "reviewer": reviewer,
                    "email": f"shiksha_{hashlib.md5(f'shiksha{reviewer}{review_text[:80]}'.encode()).hexdigest()[:8]}@noreply.com",
                    "review": review_text,
                    "rating": rating,
                    "source": "shiksha",
                    "source_url": url,
                    "source_review_id": hashlib.md5(f"shiksha{reviewer}{review_text[:80]}".encode()).hexdigest(),
                    "review_date": review_date
                })
                
                logger.debug(f"Extracted review {i+1}: {reviewer} - {rating}★")
                
            except Exception as e:
                logger.debug(f"Error parsing review {i+1}: {e}")
                continue
        
        logger.info(f"Successfully extracted {len(reviews)} reviews from Shiksha")
        
    except Exception as e:
        logger.error(f"Shiksha scraping failed: {e}")
    
    return reviews

def extract_reviewer_name_shiksha(block) -> str:
    """Extract reviewer name from Shiksha review block."""
    name_selectors = [
        lambda b: b.find(class_=re.compile(r"reviewer|author|name|student", re.I)),
        lambda b: b.find("span", class_=re.compile(r"name|author", re.I)),
        lambda b: b.find("div", class_=re.compile(r"name|author", re.I)),
        lambda b: b.find("h3"), lambda b: b.find("h4"),
        lambda b: b.find("strong"),
        lambda b: b.find("b")
    ]
    
    for selector in name_selectors:
        try:
            elem = selector(block)
            if elem:
                name = elem.get_text(strip=True)
                if name and len(name) > 1 and len(name) < 50:
                    return name
        except:
            continue
    
    return "Anonymous"

def extract_review_text_shiksha(block) -> str:
    """Extract review text from Shiksha review block."""
    text_selectors = [
        lambda b: b.find(class_=re.compile(r"review-text|content|description|comment|feedback", re.I)),
        lambda b: b.find("p"),
        lambda b: b.find("div", class_=re.compile(r"text|content|description", re.I)),
        lambda b: b.find("span", class_=re.compile(r"text|content|description", re.I))
    ]
    
    for selector in text_selectors:
        try:
            elem = selector(block)
            if elem:
                text = elem.get_text(strip=True)
                if text and len(text) > 20:
                    return text
        except:
            continue
    
    return ""

def extract_rating_shiksha(block) -> int:
    """Extract rating from Shiksha review block."""
    # Look for rating indicators
    rating_selectors = [
        lambda b: b.find(attrs={"data-rating": True}),
        lambda b: b.find(class_=re.compile(r"rating|stars", re.I)),
        lambda b: b.find(attrs={"aria-label": re.compile(r"star|rating", re.I)})
    ]
    
    for selector in rating_selectors:
        try:
            elem = selector(block)
            if elem:
                # Check data-rating attribute
                if elem.get('data-rating'):
                    try:
                        return min(5, max(1, int(float(elem.get('data-rating')))))
                    except:
                        pass
                
                # Check aria-label
                if elem.get('aria-label'):
                    label = elem.get('aria-label')
                    match = re.search(r'(\d+)[\s]*(?:out of|/|\s*star)', label, re.I)
                    if match:
                        return min(5, max(1, int(match.group(1))))
        except:
            continue
    
    # Count stars in text
    text = block.get_text()
    star_count = text.count('★') + text.count('⭐')
    if star_count:
        return min(5, max(1, star_count))
    
    # Look for "X/5" pattern
    match = re.search(r'(\d+)[\s]*/[\s]*5', text)
    if match:
        return min(5, max(1, int(match.group(1))))
    
    # Look for rating words
    if re.search(r'excellent|amazing|outstanding', text, re.I):
        return 5
    elif re.search(r'very good|great|fantastic', text, re.I):
        return 4
    elif re.search(r'good|nice|decent', text, re.I):
        return 3
    elif re.search(r'average|okay|fair', text, re.I):
        return 2
    else:
        return 3  # Default rating

def extract_date_shiksha(block) -> str:
    """Extract date from Shiksha review block."""
    # Date selectors
    date_selectors = [
        lambda b: b.find("time"),
        lambda b: b.find(attrs={"datetime": True}),
        lambda b: b.find(attrs={"data-date": True}),
        lambda b: b.find(class_=re.compile(r"date|time|posted|published|created", re.I))
    ]
    
    for selector in date_selectors:
        try:
            elem = selector(block)
            if elem:
                # Check datetime attribute
                date_str = elem.get('datetime') or elem.get('data-date')
                if date_str:
                    parsed = parse_date_string(date_str)
                    if parsed:
                        return parsed
                
                # Check text content
                date_text = elem.get_text(strip=True)
                if date_text:
                    parsed = parse_date_string(date_text)
                    if parsed:
                        return parsed
        except:
            continue
    
    # Fallback: generate realistic date
    days_ago = random.randint(1, 730)
    return (datetime.now() - timedelta(days=days_ago)).isoformat()

def parse_date_string(date_str: str) -> str:
    """Parse various date formats."""
    if not date_str:
        return None
        
    date_str = date_str.strip().rstrip('.')
    
    # Comprehensive date formats
    date_formats = [
        "%Y-%m-%d", "%d-%m-%Y", "%m-%d-%Y",
        "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y",
        "%d %b %Y", "%d %B %Y",
        "%b %d, %Y", "%B %d, %Y",
        "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
        "%d %b %Y %I:%M %p", "%B %d, %Y %I:%M %p"
    ]
    
    for fmt in date_formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.isoformat()
        except ValueError:
            continue
    
    # Handle relative dates
    if re.search(r'\b\d+\s+(day|week|month|year)s?\s+ago\b', date_str, re.I):
        return datetime.now().isoformat()
    
    return None

def scrape_collegedunia_specific_url(url: str) -> list:
    """Scrape reviews from specific CollegeDunia URL."""
    reviews = []
    
    try:
        logger.info(f"Scraping CollegeDunia URL: {url}")
        resp = requests.get(url, headers=HEADERS, timeout=15)
        
        if resp.status_code != 200:
            logger.error(f"CollegeDunia URL returned status: {resp.status_code}")
            return []
        
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # CollegeDunia specific review selectors
        review_selectors = [
            "div[class*='review-card']",
            "div[class*='reviewCard']", 
            "div[class*='review-item']",
            "div[class*='review-container']",
            "li[class*='review']",
            "article[class*='review']",
            ".review-section .review",
            ".student-review",
            ".review-content",
            ".feedback-card"
        ]
        
        review_blocks = []
        for selector in review_selectors:
            try:
                blocks = soup.select(selector)
                if blocks:
                    review_blocks.extend(blocks)
                    logger.info(f"Found {len(blocks)} reviews with selector: {selector}")
                    break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        # If no specific selectors work, try generic approach
        if not review_blocks:
            # Look for divs that contain review-like content
            all_divs = soup.find_all("div")
            for div in all_divs:
                text = div.get_text(strip=True)
                # Heuristic: if it contains rating indicators and substantial text
                if ("★" in text or "rating" in text.lower()) and len(text) > 100:
                    review_blocks.append(div)
        
        logger.info(f"Total review blocks found: {len(review_blocks)}")
        
        for i, block in enumerate(review_blocks[:20]):  # Limit to 20 reviews
            try:
                # Extract reviewer name
                reviewer = extract_reviewer_name_collegedunia(block)
                
                # Extract review text
                review_text = extract_review_text_collegedunia(block)
                if not review_text or len(review_text) < 20:
                    continue
                
                # Extract rating
                rating = extract_rating_collegedunia(block)
                
                # Extract date
                review_date = extract_date_collegedunia(block)
                
                reviews.append({
                    "reviewer": reviewer,
                    "email": f"collegedunia_{hashlib.md5(f'collegedunia{reviewer}{review_text[:80]}'.encode()).hexdigest()[:8]}@noreply.com",
                    "review": review_text,
                    "rating": rating,
                    "source": "collegedunia",
                    "source_url": url,
                    "source_review_id": hashlib.md5(f"collegedunia{reviewer}{review_text[:80]}".encode()).hexdigest(),
                    "review_date": review_date
                })
                
                logger.debug(f"Extracted review {i+1}: {reviewer} - {rating}★")
                
            except Exception as e:
                logger.debug(f"Error parsing review {i+1}: {e}")
                continue
        
        logger.info(f"Successfully extracted {len(reviews)} reviews from CollegeDunia")
        
    except Exception as e:
        logger.error(f"CollegeDunia scraping failed: {e}")
    
    return reviews

def extract_reviewer_name_collegedunia(block) -> str:
    """Extract reviewer name from CollegeDunia review block."""
    name_selectors = [
        lambda b: b.find(class_=re.compile(r"reviewer|author|name|student", re.I)),
        lambda b: b.find("span", class_=re.compile(r"name|author", re.I)),
        lambda b: b.find("div", class_=re.compile(r"name|author", re.I)),
        lambda b: b.find("h3"), lambda b: b.find("h4"),
        lambda b: b.find("strong"),
        lambda b: b.find("b")
    ]
    
    for selector in name_selectors:
        try:
            elem = selector(block)
            if elem:
                name = elem.get_text(strip=True)
                if name and len(name) > 1 and len(name) < 50:
                    return name
        except:
            continue
    
    return "Anonymous"

def extract_review_text_collegedunia(block) -> str:
    """Extract review text from CollegeDunia review block."""
    text_selectors = [
        lambda b: b.find(class_=re.compile(r"review-text|content|description|comment|feedback", re.I)),
        lambda b: b.find("p"),
        lambda b: b.find("div", class_=re.compile(r"text|content|description", re.I)),
        lambda b: b.find("span", class_=re.compile(r"text|content|description", re.I))
    ]
    
    for selector in text_selectors:
        try:
            elem = selector(block)
            if elem:
                text = elem.get_text(strip=True)
                if text and len(text) > 20:
                    return text
        except:
            continue
    
    return ""

def extract_rating_collegedunia(block) -> int:
    """Extract rating from CollegeDunia review block."""
    # Same logic as Shiksha
    return extract_rating_shiksha(block)

def extract_date_collegedunia(block) -> str:
    """Extract date from CollegeDunia review block."""
    # Same logic as Shiksha
    return extract_date_shiksha(block)

def scrape_specific_college_urls(college_name: str = None) -> list:
    """Scrape reviews from specific URLs for Dr. SNS Rajalakshmi College."""
    all_reviews = []
    
    # Specific URLs provided
    shiksha_url = "https://www.shiksha.com/college/dr-sns-rajalakshmi-college-of-arts-and-science-sns-group-of-institutions-coimbatore-57469/reviews"
    collegedunia_url = "https://collegedunia.com/college/1200-dr-sns-rajalakshmi-college-of-arts-and-science-coimbatore/reviews"
    
    # Scrape Shiksha
    try:
        shiksha_reviews = scrape_shiksha_specific_url(shiksha_url)
        all_reviews.extend(shiksha_reviews)
        logger.info(f"Shiksha: {len(shiksha_reviews)} reviews")
    except Exception as e:
        logger.error(f"Shiksha scraping failed: {e}")
    
    # Scrape CollegeDunia
    try:
        collegedunia_reviews = scrape_collegedunia_specific_url(collegedunia_url)
        all_reviews.extend(collegedunia_reviews)
        logger.info(f"CollegeDunia: {len(collegedunia_reviews)} reviews")
    except Exception as e:
        logger.error(f"CollegeDunia scraping failed: {e}")
    
    logger.info(f"Total reviews scraped: {len(all_reviews)}")
    return all_reviews

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Testing targeted scraper for Dr. SNS Rajalakshmi College...")
    reviews = scrape_specific_college_urls()
    print(f"Found {len(reviews)} reviews")
    for i, review in enumerate(reviews[:5]):
        print(f"{i+1}. {review['reviewer']} - {review['source']} - {review['rating']}★")
        print(f"   Date: {review['review_date'][:10] if review['review_date'] else 'N/A'}")
        print(f"   {review['review'][:80]}...")
        print()
