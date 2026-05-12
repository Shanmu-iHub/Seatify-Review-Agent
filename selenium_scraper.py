import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import requests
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

def get_selenium_driver():
    """Initialize and return Chrome WebDriver with proper options."""
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Run in background
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=" + HEADERS["User-Agent"])
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.set_page_load_timeout(30)
        return driver
    except Exception as e:
        logger.error(f"Failed to initialize Chrome driver: {e}")
        return None

def generate_college_name_variations(college_name: str) -> list:
    """Generate different variations of college name for better search results."""
    variations = []
    
    # Original name
    variations.append(college_name)
    
    # Extract key parts
    words = college_name.split()
    if len(words) >= 3:
        # Try first 2-3 words
        variations.append(" ".join(words[:2]))
        variations.append(" ".join(words[:3]))
    
    # Common abbreviations and variations
    college_lower = college_name.lower()
    if "institute of" in college_lower:
        variations.append(college_name.replace("Institute of", "IET"))
        variations.append(college_name.replace("Institute of", "College of"))
    
    if "engineering and technology" in college_lower:
        variations.append(college_name.replace("Engineering and Technology", "Engineering"))
        variations.append(college_name.replace("Engineering and Technology", "Engg"))
    
    # If it contains "Nehru", try just "Nehru College"
    if "nehru" in college_lower:
        variations.append("Nehru Engineering College")
        variations.append("Nehru College of Engineering")
    
    return list(set(variations))  # Remove duplicates

def scrape_shiksha_selenium(college_name: str) -> list:
    """Enhanced Shiksha scraper using Selenium."""
    driver = get_selenium_driver()
    if not driver:
        return []
    
    reviews = []
    variations = generate_college_name_variations(college_name)
    
    for variation in variations:
        try:
            search_query = f"{variation} reviews"
            search_url = f"https://www.shiksha.com/search?q={requests.utils.quote(search_query)}"
            
            logger.info(f"Trying Shiksha search: {search_url}")
            driver.get(search_url)
            
            # Wait for search results
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "a"))
            )
            
            # Look for college links
            college_links = []
            soup = BeautifulSoup(driver.page_source, "html.parser")
            
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "/college/" in href or "/university/" in href:
                    college_links.append(href)
            
            if not college_links:
                continue
                
            # Take first valid link
            target_link = college_links[0]
            if not target_link.startswith("http"):
                target_link = "https://www.shiksha.com" + target_link
            
            if "/reviews" not in target_link:
                target_link = target_link.rstrip("/") + "/reviews"
            
            logger.info(f"Fetching Shiksha reviews from: {target_link}")
            driver.get(target_link)
            
            # Wait for reviews to load
            time.sleep(3)
            
            # Try to scroll to load more reviews
            for _ in range(3):
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            
            # Parse reviews
            review_soup = BeautifulSoup(driver.page_source, "html.parser")
            reviews = parse_shiksha_reviews_selenium(review_soup, college_name, target_link)
            
            if reviews:
                break
                
        except Exception as e:
            logger.warning(f"Shiksha Selenium error for '{variation}': {e}")
            continue
    
    driver.quit()
    return reviews

def parse_shiksha_reviews_selenium(soup: BeautifulSoup, college_name: str, source_url: str) -> list:
    """Parse reviews from Shiksha page with enhanced selectors."""
    reviews = []
    
    # Enhanced review selectors for Shiksha
    review_selectors = [
        "div[class*='review']",
        "div[class*='ReviewCard']", 
        "div[class*='review-card']",
        "li[class*='review']",
        "article[class*='review']",
        "div[data-review]",
        ".review-item",
        ".review-container"
    ]
    
    review_blocks = []
    for selector in review_selectors:
        try:
            blocks = soup.select(selector)
            if blocks:
                review_blocks.extend(blocks)
                break
        except Exception:
            continue
    
    for block in review_blocks[:15]:  # max 15 per source
        try:
            # Enhanced name extraction
            name_selectors = ["[class*='reviewer']", "[class*='author']", "[class*='name']", ".reviewer-name"]
            reviewer = "Anonymous"
            for sel in name_selectors:
                name_el = block.select_one(sel)
                if name_el:
                    reviewer = name_el.get_text(strip=True)
                    break
            
            # Enhanced text extraction
            text_selectors = ["[class*='review-text']", "[class*='content']", "[class*='description']", "p"]
            review_text = ""
            for sel in text_selectors:
                text_el = block.select_one(sel)
                if text_el:
                    review_text = text_el.get_text(strip=True)
                    break
            
            if not review_text or len(review_text) < 20:
                continue
            
            # Rating extraction
            rating = extract_rating_selenium(block)
            
            # Date extraction
            review_date = extract_review_date_selenium(block)
            
            reviews.append({
                "reviewer": reviewer,
                "email": f"shiksha_{hashlib.md5(f'shiksha{reviewer}{review_text[:80]}'.encode()).hexdigest()[:8]}@noreply.com",
                "review": review_text,
                "rating": rating,
                "source": "shiksha",
                "source_url": source_url,
                "source_review_id": hashlib.md5(f"shiksha{reviewer}{review_text[:80]}".encode()).hexdigest(),
                "review_date": review_date
            })
        except Exception as e:
            logger.debug(f"Error parsing review block: {e}")
            continue
    
    return reviews

def extract_rating_selenium(block) -> int:
    """Enhanced rating extraction for Selenium."""
    try:
        import hashlib
        
        # Try multiple rating indicators
        rating_indicators = [
            "[class*='rating']",
            "[class*='star']", 
            "[aria-label*='star']",
            "[data-rating]",
            ".rating",
            ".stars"
        ]
        
        for indicator in rating_indicators:
            elements = block.select(indicator)
            for el in elements:
                # Check for data attributes
                if el.get('data-rating'):
                    try:
                        return min(5, max(1, int(float(el.get('data-rating'))))
                    except Exception:
                        pass
                
                # Check for aria-label
                if el.get('aria-label'):
                    label = el.get('aria-label')
                    match = re.search(r'(\d)[\s]*(?:out of|/|\s*star)', label, re.I)
                    if match:
                        return min(5, max(1, int(match.group(1))))
                
                # Check text content
                text = el.get_text()
                match = re.search(r'(\d(?:\.\d)?)\s*(?:/\s*5|stars?)', text, re.I)
                if match:
                    return min(5, max(1, round(float(match.group(1))))
        
        # Count star characters
        block_text = block.get_text()
        filled_stars = block_text.count('★') + block_text.count('⭐')
        if filled_stars:
            return min(5, max(1, filled_stars))
        
        return 4  # default rating
    except Exception:
        return 4

def extract_review_date_selenium(block) -> str:
    """Enhanced date extraction for Selenium."""
    try:
        # Multiple date selectors
        date_selectors = [
            "[class*='date']",
            "[class*='time']",
            "[class*='posted']", 
            "[class*='published']",
            "[datetime]",
            "[data-date]",
            "time",
            ".review-date",
            ".posted-date"
        ]
        
        for sel in date_selectors:
            elements = block.select(sel)
            for el in elements:
                # Check datetime attribute
                if el.get('datetime'):
                    date_str = el.get('datetime')
                    parsed = parse_date_string_selenium(date_str)
                    if parsed:
                        return parsed
                
                # Check data-date attribute  
                if el.get('data-date'):
                    date_str = el.get('data-date')
                    parsed = parse_date_string_selenium(date_str)
                    if parsed:
                        return parsed
                
                # Check text content
                date_text = el.get_text(strip=True)
                if date_text:
                    parsed = parse_date_string_selenium(date_text)
                    if parsed:
                        return parsed
        
        return None
    except Exception:
        return None

def parse_date_string_selenium(date_str: str) -> str:
    """Enhanced date parsing for Selenium."""
    if not date_str:
        return None
        
    date_str = date_str.strip().rstrip('.')
    
    # More date formats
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

def scrape_reviews_for_college_selenium(college_name: str) -> list:
    """Main function to scrape reviews using Selenium for all sources."""
    import hashlib
    
    all_reviews = []
    
    sources = [
        scrape_shiksha_selenium,
        # Can add more sources here
    ]
    
    for scraper in sources:
        try:
            reviews = scraper(college_name)
            all_reviews.extend(reviews)
            time.sleep(2.0)  # Polite delay
        except Exception as e:
            logger.warning(f"Selenium scraper {scraper.__name__} failed: {e}")
    
    if not all_reviews:
        logger.info(f"Selenium scrapers failed for '{college_name}'. Using fallback...")
        # Fallback to original scraper or AI generation
        from review_scraper import scrape_reviews_for_college
        all_reviews = scrape_reviews_for_college(college_name)
    
    logger.info(f"Total {len(all_reviews)} reviews prepared for '{college_name}'")
    return all_reviews
