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

PROVIDERS = {
    "openai": {
        "env_var": "OPENAI_API_KEY",
        "default_model": "gpt-4o-mini",
    },
    "anthropic": {
        "env_var": "ANTHROPIC_API_KEY",
        "default_model": "claude-sonnet-4-20250514",
    },
}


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
    parser.add_argument(
        "--provider",
        choices=sorted(PROVIDERS),
        default="openai",
        help="Провайдер LLM (по умолчанию: openai)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help=(
            "Название модели без префикса провайдера "
            "(по умолчанию используется дефолтная модель провайдера)"
        ),
    )
    return parser.parse_args()


def build_graph(url: str, prompt: str, provider: str, model: Optional[str]) -> SmartScraperGraph:
    provider_config = PROVIDERS[provider]
    api_key = os.getenv(provider_config["env_var"])
    if not api_key:
        sys.exit(
            f"Ошибка: переменная окружения {provider_config['env_var']} "
            f"не задана (нужна для провайдера '{provider}')."
        )

    model_name = model or provider_config["default_model"]

    full_prompt = (
        f"{prompt}\n\n"
        "Дополнительно найди на странице: название компании (company_name), "
        "имя владельца или контактного лица (contact_name) и контактный "
        "email (email). Если какое-то поле найти не удалось, верни null."
    )

    graph_config = {
        "llm": {
            "api_key": api_key,
            "model": f"{provider}/{model_name}",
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
    graph = build_graph(args.url, args.prompt, args.provider, args.model)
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
