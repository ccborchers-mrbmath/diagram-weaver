"""Canvas mouse regression checks. Run with python3 tests/canvas_pan.py."""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for viewport in ({"width": 771, "height": 664}, {"width": 1280, "height": 1800}):
            page = await browser.new_page(viewport=viewport)
            await page.goto("http://localhost:8080", wait_until="networkidle")
            layer = page.locator('div[style*="transform-origin"]').first
            canvas = layer.locator('..')
            box = await canvas.bounding_box()
            assert box is not None
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            await page.evaluate('''() => {
                window.middleCancelled = false;
                window.addEventListener('mousedown', e => {
                    if (e.button === 1) window.middleCancelled = e.defaultPrevented;
                }, true);
                const canvas = document.querySelector('div[style*="transform-origin"]').parentElement;
                canvas.addEventListener('mousedown', e => {
                    if (e.button === 1) window.middleCancelled = e.defaultPrevented;
                }, true);
            }''')
            await page.mouse.move(x, y)
            await page.mouse.down(button="middle")
            await page.mouse.move(x + 60, y + 40, steps=8)
            await page.mouse.up(button="middle")
            await page.wait_for_timeout(100)
            assert "translate(60px, 40px)" in (await layer.get_attribute("style") or "")
            assert await page.evaluate("window.middleCancelled")
            stopped = await layer.get_attribute("style")
            await page.mouse.move(x + 80, y + 60)
            await page.wait_for_timeout(100)
            assert await layer.get_attribute("style") == stopped

            # Middle press must work even when another button is already held.
            await page.get_by_role("button", name="Reset zoom", exact=True).click()
            await page.mouse.move(x, y)
            await page.mouse.down(button="right")
            await page.mouse.down(button="middle")
            await page.mouse.move(x + 30, y + 20, steps=4)
            await page.mouse.up(button="middle")
            await page.mouse.up(button="right")
            await page.wait_for_timeout(100)
            assert "translate(30px, 20px)" in (await layer.get_attribute("style") or "")

            # Drawing overlay must not block pan, and panning must not draw.
            await page.get_by_role("button", name="Reset zoom", exact=True).click()
            await page.get_by_role("button", name="Rectangle", exact=True).click()
            source = await page.locator('.cm-content').inner_text()
            await page.mouse.move(x, y)
            await page.mouse.down(button="middle")
            await page.mouse.move(x + 45, y + 25, steps=5)
            await page.mouse.up(button="middle")
            await page.wait_for_timeout(100)
            assert "translate(45px, 25px)" in (await layer.get_attribute("style") or "")
            assert await page.locator('.cm-content').inner_text() == source
            await page.screenshot(path=f'/tmp/browser/pan/verified-{viewport["width"]}.png')
            print(f'PASS: middle drag, browser-scroll prevention, release, button chord, drawing overlay ({viewport["width"]}px)')
            await page.close()
        await browser.close()

asyncio.run(main())
