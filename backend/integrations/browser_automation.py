"""
Browser Automation and Web Scraping for JARVIS v2.0

Provides Selenium-based browser automation:
- Headless Chrome/Firefox support
- Web scraping utilities
- Screenshot capture
- Form filling
- Element interaction
- Cookie management
"""

import logging
from typing import Optional, Dict, Any, List
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from fastapi import HTTPException

logger = logging.getLogger(__name__)


class BrowserAutomation:
    """
    Selenium-based browser automation for JARVIS.
    
    Provides web scraping and browser control capabilities.
    """
    
    def __init__(self, browser: str = 'chrome', headless: bool = True):
        """
        Initialize browser automation.
        
        Args:
            browser: 'chrome' or 'firefox'
            headless: Run browser in headless mode
        """
        self.browser_type = browser
        self.headless = headless
        self.driver: Optional[webdriver.Remote] = None
        
        logger.info(f"Browser automation initialized ({browser}, headless={headless})")
    
    def _create_driver(self) -> webdriver.Remote:
        """Create and configure web driver."""
        try:
            if self.browser_type == 'chrome':
                options = ChromeOptions()
                if self.headless:
                    options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--disable-gpu')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
                
                driver = webdriver.Chrome(options=options)
                
            elif self.browser_type == 'firefox':
                options = FirefoxOptions()
                if self.headless:
                    options.add_argument('--headless')
                options.add_argument('--width=1920')
                options.add_argument('--height=1080')
                
                driver = webdriver.Firefox(options=options)
                
            else:
                raise ValueError(f"Unsupported browser: {self.browser_type}")
            
            # Set timeouts
            driver.set_page_load_timeout(30)
            driver.implicitly_wait(10)
            
            return driver
            
        except Exception as e:
            logger.error(f"Failed to create web driver: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to initialize browser: {str(e)}. Make sure ChromeDriver/GeckoDriver is installed."
            )
    
    def start(self):
        """Start browser session."""
        if self.driver is None:
            self.driver = self._create_driver()
            logger.info("Browser session started")
    
    def stop(self):
        """Stop browser session."""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("Browser session stopped")
    
    def navigate(self, url: str) -> Dict[str, Any]:
        """
        Navigate to a URL.
        
        Args:
            url: URL to navigate to
            
        Returns:
            Page information
        """
        if not self.driver:
            self.start()
        
        try:
            self.driver.get(url)
            
            return {
                'url': self.driver.current_url,
                'title': self.driver.title,
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Navigation failed: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Navigation failed: {str(e)}"
            )
    
    def get_page_content(self) -> str:
        """
        Get current page HTML content.
        
        Returns:
            Page HTML as string
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        return self.driver.page_source
    
    def get_text_content(self, selector: Optional[str] = None) -> str:
        """
        Get text content from page or specific element.
        
        Args:
            selector: CSS selector for element (None for entire page)
            
        Returns:
            Text content
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            if selector:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                return element.text
            else:
                return self.driver.find_element(By.TAG_NAME, 'body').text
                
        except NoSuchElementException:
            raise HTTPException(status_code=404, detail=f"Element not found: {selector}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get text: {str(e)}")
    
    def find_elements(self, selector: str, attribute: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Find elements by CSS selector.
        
        Args:
            selector: CSS selector
            attribute: Optional attribute to extract from elements
            
        Returns:
            List of element data
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
            
            results = []
            for elem in elements:
                data = {
                    'text': elem.text,
                    'tag': elem.tag_name
                }
                
                if attribute:
                    data['attribute'] = elem.get_attribute(attribute)
                
                results.append(data)
            
            return results
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to find elements: {str(e)}")
    
    def click_element(self, selector: str) -> bool:
        """
        Click an element.
        
        Args:
            selector: CSS selector for element to click
            
        Returns:
            True if successful
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
            )
            element.click()
            return True
            
        except TimeoutException:
            raise HTTPException(status_code=404, detail=f"Element not clickable: {selector}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Click failed: {str(e)}")
    
    def fill_input(self, selector: str, text: str) -> bool:
        """
        Fill input field with text.
        
        Args:
            selector: CSS selector for input element
            text: Text to enter
            
        Returns:
            True if successful
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            element.clear()
            element.send_keys(text)
            return True
            
        except TimeoutException:
            raise HTTPException(status_code=404, detail=f"Input element not found: {selector}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Fill input failed: {str(e)}")
    
    def take_screenshot(self, filename: str) -> str:
        """
        Take screenshot of current page.
        
        Args:
            filename: Path to save screenshot
            
        Returns:
            Path to saved screenshot
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            self.driver.save_screenshot(filename)
            return filename
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Screenshot failed: {str(e)}")
    
    def execute_script(self, script: str) -> Any:
        """
        Execute JavaScript on the page.
        
        Args:
            script: JavaScript code to execute
            
        Returns:
            Script return value
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            return self.driver.execute_script(script)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Script execution failed: {str(e)}")
    
    def get_cookies(self) -> List[Dict[str, Any]]:
        """
        Get all cookies.
        
        Returns:
            List of cookie dictionaries
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        return self.driver.get_cookies()
    
    def add_cookie(self, cookie: Dict[str, Any]) -> bool:
        """
        Add a cookie.
        
        Args:
            cookie: Cookie dictionary
            
        Returns:
            True if successful
        """
        if not self.driver:
            raise HTTPException(status_code=400, detail="Browser not started")
        
        try:
            self.driver.add_cookie(cookie)
            return True
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Add cookie failed: {str(e)}")
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


class WebScraper:
    """
    High-level web scraping utilities.
    """
    
    @staticmethod
    def scrape_links(url: str, link_selector: str = 'a') -> List[Dict[str, str]]:
        """
        Scrape all links from a page.
        
        Args:
            url: URL to scrape
            link_selector: CSS selector for links
            
        Returns:
            List of link dictionaries
        """
        with BrowserAutomation() as browser:
            browser.navigate(url)
            
            elements = browser.find_elements(link_selector, attribute='href')
            
            links = []
            for elem in elements:
                if elem.get('attribute'):
                    links.append({
                        'text': elem['text'],
                        'url': elem['attribute']
                    })
            
            return links
    
    @staticmethod
    def scrape_text(url: str, selector: Optional[str] = None) -> str:
        """
        Scrape text content from a page.
        
        Args:
            url: URL to scrape
            selector: Optional CSS selector for specific element
            
        Returns:
            Text content
        """
        with BrowserAutomation() as browser:
            browser.navigate(url)
            return browser.get_text_content(selector)
    
    @staticmethod
    def scrape_data(url: str, selectors: Dict[str, str]) -> Dict[str, Any]:
        """
        Scrape multiple data points from a page.
        
        Args:
            url: URL to scrape
            selectors: Dictionary mapping field names to CSS selectors
            
        Returns:
            Dictionary of scraped data
        """
        with BrowserAutomation() as browser:
            browser.navigate(url)
            
            data = {}
            for field_name, selector in selectors.items():
                try:
                    data[field_name] = browser.get_text_content(selector)
                except:
                    data[field_name] = None
            
            return data


# Global browser instance (for persistent sessions)
_browser_instance: Optional[BrowserAutomation] = None


def get_browser() -> BrowserAutomation:
    """Get or create global browser instance."""
    global _browser_instance
    if _browser_instance is None:
        _browser_instance = BrowserAutomation()
    return _browser_instance


def close_browser():
    """Close global browser instance."""
    global _browser_instance
    if _browser_instance:
        _browser_instance.stop()
        _browser_instance = None
