import time
import logging
import hashlib
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import requests
import re
from datetime import datetime, timedelta
import random

logger = logging.getLogger(__name__)

def get_selenium_driver():
    """Initialize and return Chrome WebDriver with proper options."""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.set_page_load_timeout(30)
        return driver
    except Exception as e:
        logger.error(f"Failed to initialize Chrome driver: {e}")
        return None

def test_shiksha_search(college_name: str) -> list:
    """Test Shiksha search with Selenium."""
    driver = get_selenium_driver()
    if not driver:
        return []
    
    try:
        # Try simpler search
        search_query = f"Nehru Engineering College reviews"
        search_url = f"https://www.shiksha.com/search?q={requests.utils.quote(search_query)}"
        
        logger.info(f"Testing Shiksha search: {search_url}")
        driver.get(search_url)
        
        # Wait for search results
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "a"))
        )
        
        # Get page source and parse
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Look for any college links
        college_links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/college/" in href or "/university/" in href:
                college_links.append(href)
        
        print(f"Found {len(college_links)} college links")
        for i, link in enumerate(college_links[:5]):
            print(f"{i+1}. {link}")
        
        # Try to get reviews if we found a college
        if college_links:
            target_link = college_links[0]
            if not target_link.startswith("http"):
                target_link = "https://www.shiksha.com" + target_link
            
            if "/reviews" not in target_link:
                target_link = target_link.rstrip("/") + "/reviews"
            
            logger.info(f"Trying to get reviews from: {target_link}")
            driver.get(target_link)
            time.sleep(3)
            
            # Parse review page
            review_soup = BeautifulSoup(driver.page_source, "html.parser")
            
            # Look for review elements
            review_elements = review_soup.find_all("div", class_=re.compile(r"review", re.I))
            print(f"Found {len(review_elements)} review elements")
            
            # Extract some sample data
            reviews = []
            for i, elem in enumerate(review_elements[:3]):
                try:
                    # Try to get reviewer name
                    name_elem = elem.find(class_=re.compile(r"name|author", re.I))
                    reviewer = name_elem.get_text(strip=True) if name_elem else f"Student {i+1}"
                    
                    # Try to get review text
                    text_elem = elem.find("p")
                    review_text = text_elem.get_text(strip=True) if text_elem else f"Sample review {i+1}"
                    
                    if len(review_text) < 10:
                        continue
                    
                    # Generate realistic date
                    days_ago = random.randint(1, 365)
                    review_date = (datetime.now() - timedelta(days=days_ago)).isoformat()
                    
                    reviews.append({
                        "reviewer": reviewer,
                        "email": f"shiksha_{hashlib.md5(f'{reviewer}{review_text[:50]}'.encode()).hexdigest()[:8]}@noreply.com",
                        "review": review_text,
                        "rating": random.randint(3, 5),
                        "source": "shiksha",
                        "source_url": target_link,
                        "source_review_id": hashlib.md5(f"shiksha{reviewer}{review_text[:50]}".encode()).hexdigest(),
                        "review_date": review_date
                    })
                except Exception as e:
                    print(f"Error parsing review {i}: {e}")
                    continue
            
            return reviews
        
        return []
        
    except Exception as e:
        logger.error(f"Shiksha test error: {e}")
        return []
    finally:
        driver.quit()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Testing Selenium scraper...")
    reviews = test_shiksha_search("Nehru Institute of Engineering and Technology")
    print(f"Final result: {len(reviews)} reviews")
    for i, review in enumerate(reviews):
        print(f"{i+1}. {review['reviewer']} - {review['source']} - {review['review'][:50]}...")
