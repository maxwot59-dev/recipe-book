"""Работа с базой данных приложения «Моя кулинарная книга».

Модуль содержит модель Recipe и функции для создания, чтения,
добавления, изменения и удаления рецептов в SQLite.
"""

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


DB_PATH = Path(__file__).resolve().parent / "recipes.db"


@dataclass
class Recipe:
    """Хранит данные одного рецепта.

    Attributes:
        id: Уникальный идентификатор записи; None для нового рецепта.
        name: Название блюда.
        category: Категория блюда.
        ingredients: Список ингредиентов в виде текста.
        instructions: Инструкция приготовления.
        image_path: Путь к фотографии блюда или пустая строка.
    """

    id: int | None
    name: str
    category: str
    ingredients: str
    instructions: str
    image_path: str = ""


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Открывает соединение с SQLite и гарантированно закрывает его.

    Контекст соединения автоматически фиксирует транзакцию при успехе
    и откатывает её при исключении.

    Yields:
        Открытое соединение с настроенным доступом к строкам по именам столбцов.
    """
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    """Создаёт таблицу recipes, если она ещё не существует."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL,
                image_path TEXT DEFAULT ''
            )
            """
        )


def _normalize(value: str) -> str:
    """Убирает лишние пробелы и приводит текст к нижнему регистру."""
    return " ".join(value.casefold().split())


def get_all_recipes(
    search: str = "",
    category: str = "Все категории"
) -> list[Recipe]:
    """Возвращает рецепты с учётом выбранной категории и поисковой строки.

    Поиск выполняется по названию и ингредиентам. Все слова запроса
    должны присутствовать в объединённом тексте.

    Args:
        search: Текст поискового запроса.
        category: Категория или значение «Все категории».

    Returns:
        Список объектов Recipe, отсортированный по названию.
    """
    query = "SELECT * FROM recipes"
    parameters: list[str] = []

    if category != "Все категории":
        query += " WHERE category = ?"
        parameters.append(category)

    query += " ORDER BY name"

    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()

    recipes = [
        Recipe(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            ingredients=row["ingredients"],
            instructions=row["instructions"],
            image_path=row["image_path"] or ""
        )
        for row in rows
    ]

    if not search.strip():
        return recipes

    search_words = _normalize(search).split()
    result = []

    for recipe in recipes:
        searchable_text = _normalize(recipe.name + " " + recipe.ingredients)
        if all(word in searchable_text for word in search_words):
            result.append(recipe)

    return result


def add_recipe(recipe: Recipe) -> None:
    """Добавляет рецепт в базу данных.

    Args:
        recipe: Объект с данными нового рецепта.

    Raises:
        ValueError: Если в базе уже существует полностью такой рецепт.
        sqlite3.Error: Если SQLite не смог выполнить запрос.
    """
    if is_duplicate_recipe(recipe):
        raise ValueError("Такой рецепт уже существует!")

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO recipes (
                name, category, ingredients, instructions, image_path
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                recipe.name,
                recipe.category,
                recipe.ingredients,
                recipe.instructions,
                recipe.image_path
            )
        )


def update_recipe(recipe: Recipe) -> None:
    """Обновляет существующий рецепт.

    Args:
        recipe: Объект с обновлёнными данными и существующим ID.

    Raises:
        ValueError: Если ID не указан, рецепт не найден или данные дублируют
            другую запись.
        sqlite3.Error: Если SQLite не смог выполнить запрос.
    """
    if recipe.id is None:
        raise ValueError("Не указан ID рецепта.")

    if is_duplicate_recipe(recipe, exclude_id=recipe.id):
        raise ValueError(
            "Нельзя сохранить рецепт: такой рецепт уже существует!"
        )

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE recipes
            SET name = ?,
                category = ?,
                ingredients = ?,
                instructions = ?,
                image_path = ?
            WHERE id = ?
            """,
            (
                recipe.name,
                recipe.category,
                recipe.ingredients,
                recipe.instructions,
                recipe.image_path,
                recipe.id
            )
        )

        if cursor.rowcount == 0:
            raise ValueError("Рецепт не найден.")


def delete_recipe(recipe_id: int) -> None:
    """Удаляет запись рецепта по её идентификатору.

    Args:
        recipe_id: Уникальный ID рецепта.

    Raises:
        ValueError: Если запись с таким ID не найдена.
        sqlite3.Error: Если SQLite не смог выполнить запрос.
    """
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM recipes WHERE id = ?",
            (recipe_id,)
        )

        if cursor.rowcount == 0:
            raise ValueError("Рецепт не найден.")


def is_duplicate_recipe(
    recipe: Recipe,
    exclude_id: int | None = None
) -> bool:
    """Проверяет наличие другого рецепта с такими же основными данными.

    Сравниваются название, категория, ингредиенты и инструкция.
    Путь к фотографии не участвует в сравнении.

    Args:
        recipe: Проверяемый рецепт.
        exclude_id: ID записи, которую нужно исключить из сравнения
            (используется при редактировании).

    Returns:
        True, если найден дубликат; иначе False.
    """
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT id, name, category, ingredients, instructions FROM recipes"
        ).fetchall()

    for row in rows:
        if exclude_id is not None and row["id"] == exclude_id:
            continue

        same_recipe = (
            _normalize(row["name"]) == _normalize(recipe.name)
            and _normalize(row["category"]) == _normalize(recipe.category)
            and _normalize(row["ingredients"]) == _normalize(recipe.ingredients)
            and _normalize(row["instructions"]) == _normalize(recipe.instructions)
        )

        if same_recipe:
            return True

    return False
