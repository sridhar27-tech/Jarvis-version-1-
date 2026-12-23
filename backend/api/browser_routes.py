"""
Browser Automation & Web Scraping REST API Routes for JARVIS v2.0
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from integrations.browser_automation import get_browser_automation, get_web_scraper

router = APIRouter(prefix="/api/browser", tags=["Integrations"])


class BrowserStartRequest(BaseModel):
    browser: str = Field(default="chrome", pattern="^(chrome|firefox)$")
    headless: bool = Field(default=True)


class NavigateRequest(BaseModel):
    url: str = Field(..., min_length=4)


class ScrapeHtmlRequest(BaseModel):
    html: str = Field(..., min_length=1)
    base_url: Optional[str] = None
    clean: bool = True


@router.get("/status")
async def browser_status():
    """Check whether Selenium browser automation is available."""
    automation = get_browser_automation()
    return {
        "available": automation.is_available(),
        "active": automation.driver is not None,
    }


@router.post("/start")
async def start_browser(request: BrowserStartRequest):
    """Start a headless or headed browser session."""
    automation = get_browser_automation()
    started = automation.start_browser(browser=request.browser, headless=request.headless)
    return {"started": started, "browser": request.browser, "headless": request.headless}


@router.post("/navigate")
async def navigate(request: NavigateRequest):
    """Navigate the active browser session to a URL."""
    automation = get_browser_automation()
    if automation.driver is None:
        raise HTTPException(status_code=400, detail="Browser session not started. Call /api/browser/start first.")
    automation.driver.get(request.url)
    return {"url": automation.driver.current_url, "title": automation.driver.title}


@router.post("/stop")
async def stop_browser():
    """Close the active browser session."""
    automation = get_browser_automation()
    if automation.driver is not None:
        automation.driver.quit()
        automation.driver = None
    return {"stopped": True}


@router.post("/scrape")
async def scrape_html(request: ScrapeHtmlRequest):
    """Extract clean text and images from raw HTML."""
    scraper = get_web_scraper()
    text = scraper.extract_text(request.html, clean=request.clean)
    images = scraper.extract_images(request.html, base_url=request.base_url)
    return {"text": text, "images": images}
