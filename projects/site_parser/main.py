"""
Скрипт для парсинга сайта
"""

import requests
from bs4 import BeautifulSoup


def parse(url):
    """Парсит страницу."""
    response = requests.get(url, timeout=10)
    soup = BeautifulSoup(response.text, "html.parser")
    return soup.title.string if soup.title else "No title"


if __name__ == "__main__":
    url = "https://example.com"
    print(parse(url))
