"""
Browser Automation and Web Scraping for JARVIS v2.0

Provides Selenium-based browser automation:
- Headless Chrome/Firefox support
- Web scraping utilities
- Form automation
- Screenshot capture
- Dynamic content handling
- JavaScript execution support
"""

import logging
import os
from typing import Optional, Dict, Any, List
from pathlib import Path
import time

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.firefox.options import Options as FirefoxOptions
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    logging.warning("Selenium not installed. Install with: pip install selenium")

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    logging.warning("BeautifulSoup4 not installed. Install with: pip install beautifulsoup4")

from fastapi import HTTPException

logger = logging.getLogger(__name__)


class BrowserAutomation:
    """Browser automation client using Selenium."""
    
    def __init__(self):
        """Initialize browser automation client."""
        if not SELENIUM_AVAILABLE:
            logger.warning("Selenium not available. Browser automation disabled.")
        
        self.driver: Optional[Any] = None
        self.screenshots_dir = Path('data/screenshots')
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Browser automation client initialized")
    
    def is_available(self) -> bool:
        """Check if browser automation is available."""
        return SELENIUM_AVAILABLE
    
    def start_browser(self, browser: str = 'chrome', headless: bool = True) -> bool:
        """
        Start a browser instance.
        
        Args:
            browser: 'chrome' or 'firefox'
            headless: Run in headless mode
            
        Returns:
            True if successful
            
        Raises:
            HTTPException: If browser start fails
        """
        if not SELENIUM_AVAILABLE:
            raise HTTPException(
                status_code=503,
                detail="Browser automation not available. Install Selenium."
            )
        
        try:
            if browser.lower() == 'chrome':
                options = ChromeOptions()
                if headless:
                    options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--disable-gpu')
                
                self.driver = webdriver.Chrome(options=options)
            
            elif browser.lower() == 'firefox':
                options = FirefoxOptions()
                if headless:
                    options.add_argument('--headless')
                
                self.driver = webdriver.Firefox(options=options)
            
            else:
                raise ValueError(f"Unsupported browser: {browser}")
            
            logger.info(f"Started {browser} browser (headless={headless})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start browser: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to start browser: {str(e)}"
            )
    
    def stop_browser(self) -> bool:
        """Stop the browser instance."""
        if self.driver:
            try:
                self.driver.quit()
                self.driver = None
                logger.info("Browser stopped")
                return True
            except Exception as e:
                logger.error(f"Error stopping browser: {str(e)}")
                return False
        return True
    
    def navigate_to(self, url: str) -> Dict[str, Any]:
        """
        Navigate to a URL.
        
        Args:
            url: URL to navigate to
            
        Returns:
            Page information
            
        Raises:
            HTTPException: If navigation fails
        """
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started. Call start_browser() first."
            )
        
        try:
            self.driver.get(url)
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                lambda d: d.execute_script('return document.readyState') == 'complete'
            )
            
            return {
                'url': self.driver.current_url,
                'title': self.driver.title,
                'success': True
            }
            
        except Exception as e:
            logger.error(f"Navigation failed: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Navigation failed: {str(e)}"
            )
    
    def get_page_content(self) -> str:
        """Get current page HTML content."""
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started."
            )
        
        return self.driver.page_source
    
    def find_elements(self, selector: str, by: str = 'css') -> List[Dict[str, Any]]:
        """
        Find elements on page.
        
        Args:
            selector: Element selector
            by: Selector type ('css', 'xpath', 'id', 'class', 'tag')
            
        Returns:
            List of elements
        """
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started."
            )
        
        # Map selector types
        by_map = {
            'css': By.CSS_SELECTOR,
            'xpath': By.XPATH,
            'id': By.ID,
            'class': By.CLASS_NAME,
            'tag': By.TAG_NAME
        }
        
        by_type = by_map.get(by.lower(), By.CSS_SELECTOR)
        
        try:
            elements = self.driver.find_elements(by_type, selector)
            
            return [
                {
                    'text': elem.text,
                    'tag': elem.tag_name,
                    'attributes': {
                        'id': elem.get_attribute('id'),
                        'class': elem.get_attribute('class'),
                        'href': elem.get_attribute('href')
                    }
                }
                for elem in elements
            ]
            
        except Exception as e:
            logger.error(f"Element search failed: {str(e)}")
            return []
    
    def click_element(self, selector: str, by: str = 'css') -> bool:
        """Click an element."""
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started."
            )
        
        by_map = {
            'css': By.CSS_SELECTOR,
            'xpath': By.XPATH,
            'id': By.ID,
            'class': By.CLASS_NAME
        }
        
        by_type = by_map.get(by.lower(), By.CSS_SELECTOR)
        
        try:
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((by_type, selector))
            )
            element.click()
            return True
            
        except Exception as e:
            logger.error(f"Click failed: {str(e)}")
            return False
    
    def fill_input(self, selector: str, text: str, by: str = 'css') -> bool:
        """Fill an input field."""
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started."
            )
        
        by_map = {
            'css': By.CSS_SELECTOR,
            'xpath': By.XPATH,
            'id': By.ID
        }
        
        by_type = by_map.get(by.lower(), By.CSS_SELECTOR)
        
        try:
            element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((by_type, selector))
            )
            element.clear()
            element.send_keys(text)
            return True
            
        except Exception as e:
            logger.error(f"Input fill failed: {str(e)}")
            return False
    
    def take_screenshot(self, filename: Optional[str] = None) -> str:
        """
        Take a screenshot of current page.
        
        Args:
            filename: Screenshot filename (auto-generated if None)
            
        Returns:
            Screenshot file path
        """
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started."
            )
        
        if not filename:
            timestamp = int(time.time())
            filename = f"screenshot_{timestamp}.png"
        
        filepath = self.screenshots_dir / filename
        
        try:
            self.driver.save_screenshot(str(filepath))
            logger.info(f"Screenshot saved: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Screenshot failed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Screenshot failed: {str(e)}"
            )
    
    def execute_script(self, script: str) -> Any:
        """Execute JavaScript on the page."""
        if not self.driver:
            raise HTTPException(
                status_code=400,
                detail="Browser not started."
            )
        
        try:
            return self.driver.execute_script(script)
        except Exception as e:
            logger.error(f"Script execution failed: {str(e)}")
            return None
    
    def scrape_data(self, url: str, selectors: Dict[str, str]) -> Dict[str, Any]:
        """
        Scrape data from a URL using CSS selectors.
        
        Args:
            url: URL to scrape
            selectors: Dict mapping field names to CSS selectors
            
        Returns:
            Scraped data
        """
        # Navigate to URL
        self.navigate_to(url)
        
        # Wait for content to load
        time.sleep(2)
        
        # Extract data
        scraped_data = {}
        
        for field, selector in selectors.items():
            elements = self.find_elements(selector)
            
            if elements:
                if len(elements) == 1:
                    scraped_data[field] = elements[0]['text']
                else:
                    scraped_data[field] = [elem['text'] for elem in elements]
            else:
                scraped_data[field] = None
        
        return {
            'url': url,
            'data': scraped_data,
            'scraped_at': time.time()
        }


class WebScraper:
    """Web scraping utilities using BeautifulSoup."""
    
    def __init__(self):
        """Initialize web scraper."""
        if not BS4_AVAILABLE:
            logger.warning("BeautifulSoup not available. Web scraping limited.")
        
        logger.info("Web scraper initialized")
    
    def is_available(self) -> bool:
        """Check if web scraper is available."""
        return BS4_AVAILABLE
    
    def parse_html(self, html: str) -> Any:
        """Parse HTML using BeautifulSoup."""
        if not BS4_AVAILABLE:
            raise HTTPException(
                status_code=503,
                detail="BeautifulSoup not available."
            )
        
        return BeautifulSoup(html, 'html.parser')
    
    def extract_links(self, html: str, base_url: Optional[str] = None) -> List[Dict[str, str]]:
        """Extract all links from HTML."""
        soup = self.parse_html(html)
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Make absolute URL if base_url provided
            if base_url and not href.startswith('http'):
                href = base_url.rstrip('/') + '/' + href.lstrip('/')
            
            links.append({
                'url': href,
                'text': link.get_text(strip=True),
                'title': link.get('title', '')
            })
        
        return links
    
    def extract_text(self, html: str, clean: bool = True) -> str:
        """Extract text content from HTML."""
        soup = self.parse_html(html)
        
        # Remove script and style elements
        for script in soup(['script', 'style', 'meta', 'link']):
            script.decompose()
        
        text = soup.get_text()
        
        if clean:
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def extract_images(self, html: str, base_url: Optional[str] = None) -> List[Dict[str, str]]:
        """Extract all images from HTML."""
        soup = self.parse_html(html)
        images = []
        
        for img in soup.find_all('img', src=True):
            src = img['src']
            
            # Make absolute URL if base_url provided
            if base_url and not src.startswith('http'):
                src = base_url.rstrip('/') + '/' + src.lstrip('/')
            
            images.append({
                'url': src,
                'alt': img.get('alt', ''),
                'title': img.get('title', '')
            })
        
        return images


# Global instances
_browser_automation: Optional[BrowserAutomation] = None
_web_scraper: Optional[WebScraper] = None


def get_browser_automation() -> BrowserAutomation:
    """Get or create the global BrowserAutomation instance."""
    global _browser_automation
    if _browser_automation is None:
        _browser_automation = BrowserAutomation()
    return _browser_automation


def get_web_scraper() -> WebScraper:
    """Get or create the global WebScraper instance."""
    global _web_scraper
    if _web_scraper is None:
        _web_scraper = WebScraper()
    return _web_scraper