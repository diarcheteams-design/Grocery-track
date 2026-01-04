
import asyncio
from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from playwright.async_api import async_playwright, Browser
import uvicorn
import json

app = FastAPI()

# Add CORS middleware to allow all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared browser instance
browser: Browser = None

@app.on_event("startup")
async def startup_event():
    """
    On server startup, launch the Playwright browser instance.
    """
    global browser
    playwright = await async_playwright().start()
    browser = await playwright.firefox.launch(
        headless=True,
        args=['--no-sandbox', '--disable-dev-shm-usage']
    )
    print("Playwright browser launched successfully.")

@app.on_event("shutdown")
async def shutdown_event():
    """
    On server shutdown, close the Playwright browser instance.
    """
    if browser:
        await browser.close()
    print("Playwright browser closed.")

from scrapers.blinkit_scraper import scrape_blinkit

async def stream_search_results(query: str, lat: float, lng: float):
    """
    This generator function will handle the scraping process and yield
    Server-Sent Events (SSE) back to the client.
    """
    # 1. Send initial loading message
    yield f"data: {json.dumps({'status': 'loading', 'message': 'Initiating search...'})}\n\n"
    
    # 2. Scrape FAST platforms (Blinkit)
    yield f"data: {json.dumps({'status': 'progress', 'message': 'Checking Blinkit...'})}\n\n"
    try:
        global browser
        blinkit_results = await scrape_blinkit(browser, query, lat, lng)
        if blinkit_results:
            yield f"data: {json.dumps({'status': 'partial', 'data': blinkit_results})}\n\n"
        else:
            yield f"data: {json.dumps({'status': 'progress', 'message': 'No results from Blinkit.'})}\n\n"
    except Exception as e:
        print(f"An error occurred during Blinkit scraping: {e}")
        yield f"data: {json.dumps({'status': 'error', 'message': 'Failed to scrape Blinkit.'})}\n\n"

    # 3. Placeholder for scraping SLOW platforms
    yield f"data: {json.dumps({'status': 'progress', 'message': 'Checking other stores...'})}\n\n"
    await asyncio.sleep(1) # Simulate more scraping

    # 4. Send completion message
    yield f"data: {json.dumps({'status': 'complete', 'message': 'Search finished.'})}\n\n"


@app.get("/api/live-search")
async def live_search(
    request: Request,
    q: str = Query(..., min_length=1, description="Search query for products"),
    lat: float = Query(..., description="Latitude for the search location"),
    lng: float = Query(..., description="Longitude for the search location"),
):
    """
    Performs a live search for products using headless browsers and streams
    results back to the client using Server-Sent Events (SSE).
    """
    return StreamingResponse(
        stream_search_results(q, lat, lng),
        media_type="text/event-stream"
    )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
