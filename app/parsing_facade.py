from simple_logging import get_logger

class WBParsingFacade:

    def __init__(self, query: str, max_pages: int = 3):
        self.query = query
        self.max_pages = max_pages
        self.raw_file = "raw_response.json"
        self.logger = get_logger(__name__)

    async def collect_raw_data(self):
        parser = WBParser()
        await parser.run(query=self.query, max_pages=self.max_pages)

    def parse_raw_data(self):
        parser = RawResponseParser(self.raw_file)
        if not parser.load_raw_data():
            self.logger.error("❌ Не удалось загрузить raw data")
            return None

        parser.parse_all_products()

        if not parser.products:
            self.logger.error("❌ Нет обработанных товаров")
            return None

        return parser.products

    def save_results(self, products):
        save_to_excel(
            products=products,
            output_file="wb_parsed_products.xlsx"
        )

        save_to_json(
            products=products,
            output_file="wb_parsed_products.json"
        )

        save_filtered_to_excel(
            products=products,
            output_file="top_palto.xlsx",
            min_rating=4.7,
            max_price=8000,
            allowed_countries=['']
        )

        self.logger.info("✅ Результаты сохранены")

    async def run(self):
        self.logger.info("Старт парсинга Wildberries")

        await self.collect_raw_data()

        products = self.parse_raw_data()

        if not products:
            return

        self.save_results(products)

        self.logger.info(f"Готово. Найдено товаров: {len(products)}")

async def main():
    facade = WBParsingFacade(
        query="пальто из натуральной шерсти",
        max_pages=5
    )

    await facade.run()


if __name__ == "__main__":
    asyncio.run(main())