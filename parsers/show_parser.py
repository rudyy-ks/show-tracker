from datetime import datetime

from bs4 import BeautifulSoup
from fastapi import requests

from models import Source, Episode
from database import SessionLocal
from typing import List, Dict, Optional, Union, TypedDict


def get_episodes_from_site(show_title: str, source_name: str) -> List[Episode]:
    # Получаем источник из БД
    db = SessionLocal()
    source = db.query(Source).filter(Source.name == source_name).first()
    db.close()

    if not source:
        print(f"Источник {source_name} не найден в БД")
        return []

    # Формируем URL на основе данных из БД
    search_url = f"{source.base_url}{source.search_path}{show_title}"

    try:
        response = requests.get(search_url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Ошибка запроса: {e}")
        return []

    soup = BeautifulSoup(response.text, 'html.parser')
    episodes: List[Episode] = []


    # Используем селекторы из БД
    config = source.parsing_config
    for item in soup.select(config["episode_item"]):
        try:
            season = int(item.select_one(config["season"]).get_text(strip=True))
            number = int(item.select_one(config["number"]).get_text(strip=True))
            title = item.select_one(config["title"]).get_text(strip=True)
            date_str = item.select_one(config["date"]).get_text(strip=True)
            release_date = datetime.strptime(date_str, '%d.%m.%Y').date()

            episodes.append({
                'season': season,
                'number': number,
                'title': title,
                'release_date': release_date
            })
        except (ValueError, AttributeError) as e:
            print(f"Пропуск некорректной записи: {e}")
            continue

    return episodes
