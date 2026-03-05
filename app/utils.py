import json
import pandas as pd
from app.simple_logging import get_logger
logger = get_logger('saver')


def save_to_excel(products, output_file: str = 'parsed_products.xlsx', include_raw: bool = False) -> bool:
    """
    Сохранение обработанных товаров в Excel
    """
    if not products:
        logger.error(" Нет данных для сохранения")
        return False

    logger.info(f"Сохранение в Excel: {output_file}")

    df = pd.DataFrame(products)

    if not include_raw:
        raw_columns = [col for col in df.columns if col.startswith('raw_')]
        df = df.drop(columns=raw_columns)
        logger.debug(f"Удалено сырых колонок: {len(raw_columns)}")

    priority_columns = [
        'Артикул', 'Название', 'Бренд', 'Цена финальная', 'Рейтинг товара',
        'Количество отзывов', 'Название селлера', 'Размеры', 'Цвета',
        'Ссылка на товар', 'Ссылка на селлера'
    ]

    existing_priority = [col for col in priority_columns if col in df.columns]
    other_columns = [col for col in df.columns if col not in existing_priority]

    df = df[existing_priority + other_columns]

    try:
        df.to_excel(output_file, index=False, engine='openpyxl')
        logger.info(f"✅ Данные сохранены в {output_file}")
        logger.info(f"   Строк: {len(df)}, колонок: {len(df.columns)}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения Excel: {e}")
        return False


def save_to_json(products, output_file: str = 'parsed_products.json') -> bool:
    """Сохранение в JSON"""
    if not products:
        logger.error("Нет данных для сохранения")
        return False

    logger.info(f"Сохранение в JSON: {output_file}")

    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(products, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Данные сохранены в {output_file}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения JSON: {e}")
        return False


def save_filtered_to_excel(
        products,
        output_file: str = 'filtered_products.csv',
        min_rating: float = 4.5,
        max_price: float = 10000,
        allowed_countries: list = None,
) -> bool:
    """
    Сохранение с гибкими параметрами фильтрации

    Args:
        products: список товаров
        output_file: имя выходного файла
        min_rating: минимальный рейтинг
        max_price: максимальная цена
        allowed_countries: список разрешенных стран
    """
    if allowed_countries is None:
        allowed_countries = ['Россия', 'Беларусь', 'РФ', 'Белоруссия']

    if not products:
        logger.error("❌ Нет данных для сохранения")
        return False

    logger.info(f"💾 Сохранение с фильтрацией в {output_file}")
    logger.info(f"📊 Параметры: рейтинг ≥{min_rating}, цена ≤{max_price}, страны: {allowed_countries}")

    df = pd.DataFrame(products)
    initial_count = len(df)

    if 'Рейтинг товара' in df.columns:
        df = df[df['Рейтинг товара'] >= min_rating]

    if 'Цена финальная' in df.columns:
        df = df[df['Цена финальная'] <= max_price]

    country_found = False
    if 'Страна производства' in df.columns:
        df = df[df['Страна производства'].isin(allowed_countries)]
        country_found = True
    elif 'Характеристики' in df.columns:
        allowed_lower = [c.lower() for c in allowed_countries]
        mask = df['Характеристики'].astype(str).str.lower().apply(
            lambda x: any(country in x for country in allowed_lower)
        )
        df = df[mask]
        country_found = True

    if not country_found:
        logger.warning("⚠️ Не удалось найти информацию о стране производства")

    logger.info(f"📊 Результат: {len(df)} товаров из {initial_count} ({(len(df) / initial_count * 100):.1f}%)")

    if len(df) == 0:
        logger.warning("⚠️ После фильтров не осталось товаров")
        return False

    try:
        df.to_excel(output_file, index=False, engine='openpyxl')
        logger.info(f"✅ Сохранено в {output_file}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка: {e}")
        return False