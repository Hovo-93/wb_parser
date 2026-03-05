import json
import pandas as pd
from typing import List, Dict, Any, Optional
from pathlib import Path

from simple_logging import get_logger
from utils import save_to_excel, save_to_json, save_filtered_to_excel


class RawResponseParser:
    """
    Позволяет извлекать товары из raw_response.json и сохранять в нужном формате
    """

    def __init__(self, raw_file_path: str = 'raw_response.json'):

        self.raw_file_path = Path(raw_file_path)
        self.raw_data = None
        self.products = []
        self.metadata = {}

        self.logger = get_logger('WBParser')


    def load_raw_data(self) -> bool:
        """
        Загрузка сырых данных из JSON файла
        """
        try:
            if not self.raw_file_path.exists():
                self.logger.error(f"❌ Файл {self.raw_file_path} не найден")
                return False

            self.logger.info(f"📂 Загрузка данных из {self.raw_file_path}...")
            with open(self.raw_file_path, 'r', encoding='utf-8') as f:
                self.raw_data = json.load(f)

            self.logger.info(f"✅ Данные успешно загружены")
            return True

        except json.JSONDecodeError as e:
            self.logger.error(f"❌ Ошибка парсинга JSON: {e}")
            return False
        except Exception as e:
            self.logger.error(f"❌ Ошибка загрузки файла: {e}")
            return False

    def parse_price(self, price_value: Optional[int]) -> float:
        """Конвертация цены из копеек в рубли"""
        return price_value / 100 if price_value else 0.0

    def _product_info(self, product: Dict) -> Optional[Dict[str, Any]]:
        """
        Извлечение информации об одном товаре
        """
        try:
            product_id = product.get('id')

            name = product.get('name', '')
            brand = product.get('brand', '')
            product_url = f"https://www.wildberries.ru/catalog/{product_id}/detail.aspx"

            first_size = product.get('sizes', [{}])[0]
            price_data = first_size.get('price', {})

            basic_price = self.parse_price(price_data.get('basic', 0))
            product_price = self.parse_price(price_data.get('product', 0))
            final_price = product_price or basic_price

            sizes = []
            sizes_with_prices = []
            total_stocks = 0

            for size in product.get('sizes', []):
                size_name = size.get('name', '')
                if size_name:
                    sizes.append(size_name)

                    size_price = size.get('price', {})
                    size_product_price = self.parse_price(size_price.get('product', 0))
                    if size_product_price:
                        sizes_with_prices.append(f"{size_name}: {size_product_price} руб.")

                if size.get('wh'):
                    total_stocks += 1

                for stock in size.get('stocks', []):
                    total_stocks += stock.get('qty', 0)

            images = []
            pics_count = product.get('pics', 0)
            if pics_count and product_id:
                vol = product_id // 100000
                part = product_id // 1000

                for i in range(1, min(pics_count + 1, 20)):
                    img_url = f"https://basket-{i:02d}.wbbasket.ru/vol{vol}/part{part}/{product_id}/images/c516x688/{i}.webp"
                    images.append(img_url)

            colors = []
            for color in product.get('colors', []):
                color_name = color.get('name', '')
                if color_name:
                    colors.append(color_name)

            characteristics = []

            if colors:
                characteristics.append(f"Цвет: {', '.join(colors)}")

            if brand:
                characteristics.append(f"Бренд: {brand}")

            if product.get('supplierRating'):
                characteristics.append(f"Рейтинг продавца: {product['supplierRating']}")

            if product.get('subject'):
                characteristics.append(f"Категория: {product['subject']}")

            supplier_name = product.get('supplier', '')
            supplier_id = product.get('supplierId', '')
            supplier_link = f"https://www.wildberries.ru/seller/{supplier_id}" if supplier_id else ''

            rating = product.get('rating', 0)
            feedbacks = product.get('feedbacks', 0)
            nm_feedbacks = product.get('nmFeedbacks', 0)
            review_rating = product.get('reviewRating', 0)

            total_feedbacks = max(feedbacks, nm_feedbacks)

            volume = product.get('volume', 0)
            weight = product.get('weight', 0)

            description = product.get('description', '')

            self.logger.debug(f"✅ Обработан товар: {product_id} - {name[:50]}...")

            return {
                'Артикул': product_id,
                'Название': name,
                'Бренд': brand,
                'Ссылка на товар': product_url,
                'Цена финальная': final_price,
                'Цена базовая': basic_price,
                'Цена со скидкой': product_price if product_price else basic_price,
                'Размеры с ценами': '; '.join(sizes_with_prices),
                'Название селлера': supplier_name,
                'ID продавца': supplier_id,
                'Ссылка на селлера': supplier_link,
                'Рейтинг продавца': product.get('supplierRating', 0),
                'Размеры': ', '.join(sizes),
                'Остатки': total_stocks,
                'Цвета': ', '.join(colors),
                'Ссылки на изображения': ', '.join(images[:5]),
                'Количество изображений': pics_count,
                'Рейтинг товара': rating,
                'Рейтинг отзывов': review_rating,
                'Количество отзывов': total_feedbacks,
                'Характеристики': '; '.join(characteristics),
                'Описание': description,
                'Вес упаковки': weight,
                'Объем': volume,
                'Категория': product.get('subject', ''),
                'ID категории': product.get('subjectId', ''),
                'raw_brand_id': product.get('brandId'),
                'raw_supplier_flags': product.get('supplierFlags'),
                'raw_view_flags': product.get('viewFlags'),
            }

        except Exception as e:
            self.logger.error(f"❌ Ошибка при парсинге товара {product.get('id')}: {e}")
            return None

    def parse_all_products(self) -> List[Dict[str, Any]]:
        """
        Парсинг всех товаров из загруженных данных

        Returns:
            список обработанных товаров
        """
        if not self.raw_data:
            self.logger.error("❌ Сначала загрузите данные через load_raw_data()")
            return []

        products_raw = []

        if 'products' in self.raw_data:
            products_raw = self.raw_data.get('products', [])
        else:
            self.logger.warning("⚠️ Не удалось найти поле 'products' в данных")

        self.logger.info(f"📦 Найдено сырых товаров: {len(products_raw)}")

        self.products = []
        success_count = 0
        error_count = 0

        for idx, product in enumerate(products_raw, 1):
            parsed_product = self._product_info(product)
            if parsed_product:
                self.products.append(parsed_product)
                success_count += 1
            else:
                error_count += 1

            if idx % 10 == 0 or idx == len(products_raw):
                self.logger.info(f"  Прогресс: {idx}/{len(products_raw)} (✅ {success_count}, ❌ {error_count})")

        self.logger.info(f"✅ Успешно обработано товаров: {len(self.products)}")
        return self.products

    def analyze_sellers(self) -> Optional[pd.DataFrame]:
        """Анализ продавцов"""
        if not self.products:
            self.logger.warning("Нет данных для анализа продавцов")
            return None

        self.logger.info("Анализ продавцов...")

        df = pd.DataFrame(self.products)

        seller_stats = df.groupby('Название селлера').agg({
            'Артикул': 'count',
            'Цена финальная': ['mean', 'min', 'max'],
            'Рейтинг товара': 'mean',
            'Количество отзывов': 'sum'
        }).round(2)

        seller_stats.columns = ['количество_товаров', 'средняя_цена', 'мин_цена', 'макс_цена',
                                'средний_рейтинг', 'всего_отзывов']
        seller_stats = seller_stats.sort_values('количество_товаров', ascending=False)

        return seller_stats
