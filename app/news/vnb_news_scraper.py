from datetime import datetime
import requests
from bs4 import BeautifulSoup
import time
import logging

# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


BASE_URL = "https://vietnambiz.vn/"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36"
}


def make_request_with_retry(url, headers, max_retries=3, delay=1):
    """Make HTTP request with retry logic"""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                return response
            else:
                logger.warning(f"HTTP {response.status_code} for {url}, attempt {attempt + 1}")
        except requests.exceptions.RequestException as e:
            logger.warning(f"Request failed for {url}, attempt {attempt + 1}: {e}")
            if attempt < max_retries - 1:
                time.sleep(delay * (attempt + 1))  # Exponential backoff
            else:
                logger.error(f"Failed to fetch {url} after {max_retries} attempts")
                return None
    return None

def fetch_vnb_news(date_post=""):
    """
    date_post format: 'd-m-yyyy'
    """
    if date_post:
        url = f"https://vietnambiz.vn/chung-khoan/{date_post}.htm"
    else:
        url = "https://vietnambiz.vn/chung-khoan.htm"

    response = make_request_with_retry(url, headers)
    if not response:
        logger.error(f"Failed to fetch main page: {url}")
        return []
        
    soup = BeautifulSoup(response.content, "html.parser")
    # list_posts = soup.find_all("div", class_="news-stream")
    posts = soup.find_all("div", class_="item")
    logger.info(f"Found {len(posts)} posts to process")
    
    new_data = []
    for post in posts:
        try:
            # Defensive programming - check if elements exist
            title_elem = post.find("h3")
            if not title_elem:
                logger.debug("No title found in post, skipping...")
                continue
            title = title_elem.text.strip()
            
            link_elem = post.find("a")
            if not link_elem or not link_elem.get("href"):
                logger.debug("No link found in post, skipping...")
                continue
            link = link_elem["href"]
            
            time_elem = post.find("span", class_="timeago need-get-timeago")
            if not time_elem:
                logger.debug("No time element found in post, skipping...")
                continue
            raw_time = time_elem.get_text(strip=True)
            
            # Parse time with error handling
            try:
                clean_time = datetime.strptime(raw_time, "%H:%M | %d/%m/%Y")
            except ValueError as e:
                logger.warning(f"Failed to parse time '{raw_time}': {e}")
                continue
            # Keep as datetime object for Pydantic schema compatibility

            full_link = f"{BASE_URL}{link}" if not link.startswith("http") else link

            logger.debug(f"Processing: {title}")
            logger.debug(f"Link: {full_link}")
            logger.debug(f"Date: {clean_time}")
            
            # Fetch content with retry logic
            html_content = None
            if full_link:
                detail_resp = make_request_with_retry(full_link, headers)
                if detail_resp and detail_resp.status_code == 200:
                    detail_soup = BeautifulSoup(detail_resp.content, "html.parser")
                    html_block = detail_soup.find("div", class_="vnbcb-content flex")
                    if html_block:
                        raw_text = html_block.get_text(separator="\n", strip=True)
                        html_content = " ".join(raw_text.split())
                        logger.debug(f"Content fetched successfully, length: {len(html_content)}")
                    else:
                        logger.warning(f"No content block found for: {full_link}")
                else:
                    logger.warning(f"Failed to fetch content for: {full_link}")

            # Only add if we have all required data
            if title and full_link and clean_time and html_content:
                new_data.append(
                    {
                        "title": title,
                        "link": full_link,
                        "date": clean_time,  # Changed from 'time' to 'date' to match schema
                        "content": html_content,  # Changed from 'html_content' to 'content' to match schema
                    }
                )
                logger.info(f"Successfully processed article: {title[:50]}...")
            else:
                logger.warning(f"Missing data for post: title={bool(title)}, link={bool(full_link)}, time={bool(clean_time)}, content={bool(html_content)}")
        except Exception as e:
            logger.error(f"Error processing post: {e}", exc_info=True)
            continue  # Continue with next post instead of breaking
    
    logger.info(f"Successfully processed {len(new_data)} articles out of {len(posts)} posts")
    return new_data


# news = fetch_vnb_news(date_post="")
