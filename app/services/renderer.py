from app.core.config import settings


async def render_page(url: str, infinite_scroll_steps: int = 0) -> str:
    if not settings.playwright_enabled:
        raise RuntimeError("Playwright rendering is disabled")
    from playwright.async_api import async_playwright

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        page = await browser.new_page(user_agent=settings.crawler_user_agent)
        await page.goto(url, wait_until="networkidle", timeout=settings.playwright_timeout_ms)
        for _ in range(min(infinite_scroll_steps, 5)):
            await page.mouse.wheel(0, 2000)
            await page.wait_for_timeout(500)
        html = await page.content()
        await browser.close()
        return html
