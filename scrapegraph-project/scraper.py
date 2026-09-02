"""CLI-скрипт для извлечения лидов (компания, контакт, email) с сайта
с помощью SmartScraperGraph (scrapegraphai). Результат дописывается в leads.csv.
"""

import argparse
import csv
import os
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from scrapegraphai.graphs import SmartScraperGraph

load_dotenv()

CSV_PATH = Path(__file__).resolve().parent / "leads.csv"
CSV_FIELDS = ["url", "company_name", "contact_name", "email", "prompt"]


class Lead(BaseModel):
    company_name: Optional[str] = Field(
        default=None, description="Название компании"
    )
    contact_name: Optional[str] = Field(
        default=None, description="Имя владельца или контактного лица"
    )
    email: Optional[str] = Field(default=None, description="Контактный email")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Извлекает название компании, контактное лицо и email с сайта "
            "и дописывает результат в leads.csv"
        )
    )
    parser.add_argument("url", help="URL страницы для анализа")
    parser.add_argument("prompt", help="Текстовый запрос (prompt) для LLM")
    return parser.parse_args()


def build_graph(url: str, prompt: str) -> SmartScraperGraph:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        sys.exit("Ошибка: переменная окружения OPENAI_API_KEY не задана.")

    full_prompt = (
        f"{prompt}\n\n"
        "Дополнительно найди на странице: название компании (company_name), "
        "имя владельца или контактного лица (contact_name) и контактный "
        "email (email). Если какое-то поле найти не удалось, верни null."
    )

    graph_config = {
        "llm": {
            "api_key": api_key,
            "model": "openai/gpt-4o-mini",
        },
        "verbose": False,
        "headless": True,
    }

    return SmartScraperGraph(
        prompt=full_prompt,
        source=url,
        schema=Lead,
        config=graph_config,
    )


def append_to_csv(row: dict) -> None:
    file_exists = CSV_PATH.exists()
    with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def main() -> None:
    args = parse_args()
    graph = build_graph(args.url, args.prompt)
    result = graph.run()

    row = {
        "url": args.url,
        "company_name": result.get("company_name"),
        "contact_name": result.get("contact_name"),
        "email": result.get("email"),
        "prompt": args.prompt,
    }
    append_to_csv(row)

    print(f"Готово. Результат добавлен в {CSV_PATH}")
    print(row)


if __name__ == "__main__":
    main()
