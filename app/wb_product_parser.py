import asyncio
import json
from playwright.async_api import async_playwright
from simple_logging import get_logger


class WBParser:
    def __init__(self):
        self.products_data = []
        self.logger = get_logger(__name__)

    async def _parse_products(self, page):
        async def handle_response(response):
            if 'search' in response.url and 'resultset=catalog' in response.url:
                self.logger.info("🔍 Найден API каталога")

                try:
                    data = await response.json()

                    with open('raw_response.json', 'w', encoding='utf-8') as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)

                    self.logger.info("✅ Ответ сохранен в raw_response.json")

                except Exception as e:
                    self.logger.error(f"❌ Ошибка обработки ответа: {e}")

        page.on('response', handle_response)

    async def run(self, query: str, max_pages: int = 3):
        async with async_playwright() as p:
            self.logger.info("🚀 Запуск браузера")

            browser = await p.chromium.launch(
                headless=False,
                args=['--disable-blink-features=AutomationControlled']
            )

            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='ru-RU'
            )

            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            """)

            page = await context.new_page()

            await self._parse_products(page)

            self.logger.info("🌐 Загружаем главную страницу...")
            await page.goto('https://www.wildberries.ru')
            await page.wait_for_timeout(3000)

            # Принимаем куки если есть
            try:
                accept_button = await page.wait_for_selector(
                    'button:has-text("Принять")',
                    timeout=5000
                )
                await accept_button.click()
                self.logger.info("🍪 Куки приняты")
            except Exception:
                self.logger.debug("Кнопка принятия куки не найдена")

            search_url = f"https://www.wildberries.ru/catalog/0/search.aspx?search={query.replace(' ', '%20')}"
            self.logger.info(f"🔍 Поиск: {search_url}")

            await page.goto(search_url)

            for page_num in range(max_pages):
                self.logger.info(f"📄 Страница {page_num + 1}")

                await page.wait_for_timeout(5000)

                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await page.wait_for_timeout(2000)

                if page_num < max_pages - 1:
                    try:
                        next_button = await page.wait_for_selector(
                            'a.pagination-next, a[aria-label="Следующая страница"]',
                            timeout=3000
                        )

                        if next_button:
                            await next_button.click()
                            self.logger.info("➡️ Переход на следующую страницу")
                            await page.wait_for_timeout(3000)

                    except Exception:
                        self.logger.warning("⛔ Достигнут конец страниц")
                        break

            self.logger.info(f"✨ Сбор завершен! Всего товаров: {len(self.products_data)}")