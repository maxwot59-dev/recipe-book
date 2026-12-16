"""Графическое приложение «Моя кулинарная книга».

Модуль отвечает за интерфейс, проверку пользовательского ввода,
работу с изображениями и вызов функций модуля database.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import shutil
import sqlite3
from uuid import uuid4
from collections.abc import Callable

from PIL import Image, ImageTk, UnidentifiedImageError

from database import (
    Recipe,
    initialize_database,
    get_all_recipes,
    add_recipe,
    update_recipe,
    delete_recipe
)


BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"

CATEGORIES = [
    "Салаты",
    "Супы",
    "Десерты",
    "Горячее",
    "Закуски",
    "Выпечка",
    "Напитки",
    "Другое"
]


class RecipeApp:
    """Главное приложение для управления рецептами."""

    def __init__(self, root: tk.Tk) -> None:
        """Инициализирует окно приложения и подготавливает его данные.
        
        Args:
            root: Главное окно Tkinter, в котором размещается интерфейс.
        """
        self.root = root
        self.root.title("Моя кулинарная книга")
        self.root.geometry("1200x780")
        self.root.minsize(950, 650)
        self.root.configure(bg="#F7F5EF")

        self.selected_id: int | None = None
        self.selected_image: str = ""
        self.preview_image: ImageTk.PhotoImage | None = None
        self.card_images: list[ImageTk.PhotoImage] = []

        IMAGES_DIR.mkdir(exist_ok=True)

        self.setup_styles()
        self.create_interface()
        self.refresh_recipes()

    def setup_styles(self) -> None:
        """Настраивает единый внешний вид стандартных элементов ttk."""

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TButton",
            font=("Segoe UI", 10),
            padding=8
        )

        style.configure(
            "TCombobox",
            padding=6,
            font=("Segoe UI", 10)
        )

        style.configure(
            "TEntry",
            padding=8,
            font=("Segoe UI", 10)
        )



    def create_interface(self) -> None:
        """Создаёт основную структуру окна: шапку, каталог и редактор."""

        header = tk.Frame(
            self.root,
            bg="#52796F",
            height=85
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="🍃 МОЯ КУЛИНАРНАЯ КНИГА",
            font=("Segoe UI", 22, "bold"),
            bg="#52796F",
            fg="white"
        ).pack(side="left", padx=25, pady=20)

        tk.Label(
            header,
            text="Твоя коллекция любимых блюд",
            font=("Segoe UI", 11),
            bg="#52796F",
            fg="#E5EDE8"
        ).pack(side="right", padx=25)

        main = tk.Frame(
            self.root,
            bg="#F7F5EF",
            padx=18,
            pady=18
        )
        main.pack(fill="both", expand=True)

        main.columnconfigure(0, weight=3, uniform="panels")
        main.columnconfigure(1, weight=2, uniform="panels")
        main.rowconfigure(0, weight=1)

        self.catalog_panel = tk.Frame(
            main,
            bg="#F7F5EF"
        )
        self.catalog_panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 12)
        )

        self.editor_panel = tk.Frame(
            main,
            bg="white",
            padx=18,
            pady=15,
            highlightbackground="#E1E3DA",
            highlightthickness=1
        )
        self.editor_panel.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(12, 0)
        )

        self.create_catalog(self.catalog_panel)
        self.create_editor(self.editor_panel)



    def create_catalog(self, parent: tk.Frame) -> None:
        """Создаёт панель каталога с поиском, фильтром и прокруткой.
        
        Args:
            parent: Родительский виджет, внутри которого строится каталог.
        """

        catalog = tk.Frame(parent, bg="#F7F5EF")
        catalog.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 15)
        )

        tk.Label(
            catalog,
            text="Мои рецепты",
            font=("Segoe UI", 19, "bold"),
            bg="#F7F5EF",
            fg="#354F45"
        ).pack(anchor="w", pady=(0, 12))

        search_frame = tk.Frame(
            catalog,
            bg="white",
            padx=10,
            pady=5
        )
        search_frame.pack(fill="x", pady=(0, 10))

        tk.Label(
            search_frame,
            text="🔍",
            bg="white",
            font=("Segoe UI", 13)
        ).pack(side="left")

        self.search_var = tk.StringVar()

        ttk.Entry(
            search_frame,
            textvariable=self.search_var
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=8
        )

        self.search_var.trace_add(
            "write",
            lambda *_: self.refresh_recipes()
        )

        filter_frame = tk.Frame(
            catalog,
            bg="#F7F5EF"
        )
        filter_frame.pack(fill="x", pady=(0, 12))

        tk.Label(
            filter_frame,
            text="Категория:",
            font=("Segoe UI", 10, "bold"),
            bg="#F7F5EF",
            fg="#354F45"
        ).pack(side="left", padx=(0, 10))

        self.category_var = tk.StringVar(
            value="Все категории"
        )

        category_box = ttk.Combobox(
            filter_frame,
            textvariable=self.category_var,
            values=["Все категории"] + CATEGORIES,
            state="readonly",
            width=22
        )
        category_box.pack(side="left")

        category_box.bind(
            "<<ComboboxSelected>>",
            lambda event: self.refresh_recipes()
        )

        self.count_label = tk.Label(
            catalog,
            text="Найдено рецептов: 0",
            font=("Segoe UI", 9),
            bg="#F7F5EF",
            fg="#777777"
        )
        self.count_label.pack(anchor="w", pady=(0, 7))

        list_container = tk.Frame(
            catalog,
            bg="#F7F5EF"
        )
        list_container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            list_container,
            bg="#F7F5EF",
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            list_container,
            orient="vertical",
            command=self.canvas.yview
        )

        self.cards_frame = tk.Frame(
            self.canvas,
            bg="#F7F5EF"
        )

        self.cards_window = self.canvas.create_window(
            (0, 0),
            window=self.cards_frame,
            anchor="nw"
        )

        self.cards_frame.bind(
            "<Configure>",
            lambda event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.cards_window,
                width=event.width
            )
        )

        self.canvas.configure(
            yscrollcommand=scrollbar.set
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.canvas.bind_all(
            "<MouseWheel>",
            self.on_mousewheel
        )

    def create_editor(self, parent: tk.Frame) -> None:
        """Создаёт форму для ввода и изменения данных рецепта.
        
        Args:
            parent: Родительский виджет панели редактора.
        """

        editor = tk.Frame(
            parent,
            bg="white",
            padx=18,
            pady=15,
            highlightbackground="#E1E3DA",
            highlightthickness=1
        )

        editor.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        tk.Label(
            editor,
            text="Информация о блюде",
            font=("Segoe UI", 16, "bold"),
            bg="white",
            fg="#354F45"
        ).pack(anchor="w", pady=(0, 12))

        self.create_field(editor, "Название блюда:")

        self.name_entry = ttk.Entry(editor)
        self.name_entry.pack(fill="x", pady=(0, 10))

        self.create_field(editor, "Категория:")

        self.category_input = ttk.Combobox(
            editor,
            values=CATEGORIES,
            state="readonly"
        )
        self.category_input.pack(fill="x", pady=(4, 10))

        self.create_field(editor, "Ингредиенты:")

        self.ingredients_text = tk.Text(
            editor,
            height=5,
            font=("Segoe UI", 10),
            wrap="word",
            relief="solid",
            bd=1
        )
        self.ingredients_text.pack(
            fill="x",
            pady=(4, 10)
        )

        self.create_field(editor, "Приготовление:")

        self.instructions_text = tk.Text(
            editor,
            height=5,
            font=("Segoe UI", 10),
            wrap="word",
            relief="solid",
            bd=1
        )
        self.instructions_text.pack(
            fill="x",
            pady=(4, 10)
        )

        self.create_field(editor, "Фотография блюда:")

        image_frame = tk.Frame(editor, bg="white")
        image_frame.pack(fill="x", pady=7)

        self.image_label = tk.Label(
            image_frame,
            text="Фото не выбрано",
            bg="#F0F1EB",
            fg="#777777",
            width=23,
            height=5
        )
        self.image_label.pack(side="left")

        ttk.Button(
            image_frame,
            text="Выбрать фото",
            command=self.choose_image
        ).pack(side="left", padx=10)

        buttons = tk.Frame(editor, bg="white")
        buttons.pack(fill="x", pady=(10, 0))

        self.create_button(
            buttons,
            "＋ Добавить рецепт",
            self.add,
            "#52796F"
        )

        self.create_button(
            buttons,
            "✎ Сохранить изменения",
            self.edit,
            "#52796F"
        )

        self.create_button(
            buttons,
            "Удалить рецепт",
            self.remove,
            "#BC6C5A"
        )

        self.create_button(
            buttons,
            "Очистить форму",
            self.clear_form,
            "#8B9A91"
        )

    def create_field(
        self,
        parent: tk.Frame,
        text: str
    ) -> None:
        """Размещает текстовую подпись над полем ввода.
        
        Args:
            parent: Виджет, в котором размещается подпись.
            text: Текст подписи.
        """

        tk.Label(
            parent,
            text=text,
            bg="white",
            fg="#354F45",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

    def create_button(
        self,
        parent: tk.Frame,
        text: str,
        command: Callable[[], None],
        color: str
    ) -> None:
        """Создаёт и размещает кнопку с заданным действием.
        
        Args:
            parent: Родительский виджет кнопки.
            text: Надпись на кнопке.
            command: Функция, вызываемая при нажатии.
            color: Цвет фона кнопки.
        """

        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg="white",
            activebackground="#354F45",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=9
        )

        button.pack(fill="x", pady=3)

    def on_mousewheel(self, event) -> None:
        """Прокручивает список рецептов при вращении колёсика мыши.
        
        Args:
            event: Событие Tkinter, содержащее величину прокрутки.
        """

        self.canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units"
        )

    def refresh_recipes(self) -> None:
        """Перестраивает список карточек с учётом поиска и категории.
        
        При ошибке SQLite показывает пользователю сообщение.
        """

        try:
            for widget in self.cards_frame.winfo_children():
                widget.destroy()

            self.card_images.clear()

            recipes = get_all_recipes(
                search=self.search_var.get().strip(),
                category=self.category_var.get()
            )

            self.count_label.config(
                text=f"Найдено рецептов: {len(recipes)}"
            )

            if not recipes:
                tk.Label(
                    self.cards_frame,
                    text="Рецепты не найдены.\nДобавьте новое блюдо!",
                    font=("Segoe UI", 13),
                    bg="#F7F5EF",
                    fg="#777777",
                    justify="center"
                ).pack(pady=60)

                return

            for recipe in recipes:
                self.create_recipe_card(recipe)

            self.canvas.yview_moveto(0)

        except sqlite3.Error as error:
            messagebox.showerror(
                "Ошибка базы данных",
                str(error)
            )

    def create_recipe_card(self, recipe: Recipe) -> None:
        """Создаёт визуальную карточку одного рецепта.
        
        Args:
            recipe: Объект рецепта, данные которого отображаются.
        """

        card = tk.Frame(
            self.cards_frame,
            bg="white",
            padx=10,
            pady=10,
            highlightbackground="#E1E3DA",
            highlightthickness=1
        )

        card.pack(
            fill="x",
            pady=5,
            padx=3
        )

        image_label = tk.Label(
            card,
            text="🍽",
            bg="#F0F1EB",
            width=13,
            height=6,
            font=("Segoe UI", 22)
        )

        image_label.pack(side="left", padx=(0, 12))

        if recipe.image_path:
            path = BASE_DIR / recipe.image_path

            if path.is_file():
                try:
                    with Image.open(BASE_DIR / path) as image:
                        image = image.convert("RGB")
                        image.thumbnail((115, 85))
                        photo = ImageTk.PhotoImage(image)

                    self.card_images.append(photo)

                    image_label.config(
                        image=photo,
                        text="",
                        width=115,
                        height=85
                    )

                except (OSError, UnidentifiedImageError):
                    pass

        info = tk.Frame(card, bg="white")

        info.pack(
            side="left",
            fill="both",
            expand=True
        )

        tk.Label(
            info,
            text=recipe.name,
            font=("Segoe UI", 12, "bold"),
            bg="white",
            fg="#354F45",
            anchor="w",
            wraplength=250
        ).pack(anchor="w")

        tk.Label(
            info,
            text=recipe.category,
            font=("Segoe UI", 9),
            bg="white",
            fg="#8A9B8F"
        ).pack(anchor="w", pady=4)

        tk.Button(
            info,
            text="Открыть рецепт →",
            command=lambda r=recipe: self.select_recipe(r),
            bg="#E8EEE8",
            fg="#354F45",
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=3)

    def select_recipe(self, recipe: Recipe) -> None:
        """Загружает данные выбранного рецепта в форму редактирования.
        
        Args:
            recipe: Рецепт, выбранный пользователем в каталоге.
        """

        self.selected_id = recipe.id
        self.selected_image = recipe.image_path

        self.clear_fields()

        self.name_entry.insert(0, recipe.name)
        self.category_input.set(recipe.category)

        self.ingredients_text.insert(
            "1.0",
            recipe.ingredients
        )

        self.instructions_text.insert(
            "1.0",
            recipe.instructions
        )

        self.show_image(recipe.image_path)

    def choose_image(self) -> None:
        """Открывает диалог выбора и проверяет выбранный файл изображения."""

        path = filedialog.askopenfilename(
            title="Выберите фотографию блюда",
            filetypes=[
                (
                    "Изображения",
                    "*.png *.jpg *.jpeg *.bmp *.gif"
                )
            ]
        )

        if not path:
            return

        try:
            with Image.open(BASE_DIR / path) as image:
                image.verify()

            self.selected_image = path
            self.show_image(path)

        except (OSError, UnidentifiedImageError) as error:
            messagebox.showerror(
                "Ошибка фотографии",
                f"Не удалось открыть изображение:\n{error}"
            )

    def show_image(self, path: str) -> None:
        """Загружает миниатюру фотографии в поле предпросмотра.
        
        Args:
            path: Путь к файлу изображения.
        """

        self.preview_image = None

        if not path or not (BASE_DIR / path).is_file():
            self.image_label.config(
                image="",
                text="Фото не найдено"
            )
            return

        try:
            with Image.open(BASE_DIR / path) as image:
                image = image.convert("RGB")
                image.thumbnail((150, 100))
                photo = ImageTk.PhotoImage(image)

            self.preview_image = photo

            self.image_label.config(
                image=photo,
                text="",
                width=150,
                height=100
            )

        except (OSError, UnidentifiedImageError) as error:
            messagebox.showerror("Ошибка", str(error))
    
    def save_image(self) -> str:
        """Сохраняет выбранное фото в папку проекта images.
        
        Returns:
            Путь к сохранённой фотографии или пустую строку, если фото не выбрано.
        
        Raises:
            FileNotFoundError: Если исходный файл фотографии отсутствует.
            ValueError: Если расширение файла не поддерживается.
            OSError: Если файл не удалось скопировать.
        """

        if not self.selected_image:
            return ""

        source = BASE_DIR / self.selected_image

        if not source.is_file():
            raise FileNotFoundError(
                "Фотография не найдена."
            )

        if source.parent.resolve() == IMAGES_DIR.resolve():
            return source.resolve().relative_to(BASE_DIR).as_posix()

        extension = source.suffix.lower()

        if extension not in (
            ".png", ".jpg", ".jpeg", ".bmp", ".gif"
        ):
            raise ValueError(
                "Неподдерживаемый формат фотографии."
            )

        destination = IMAGES_DIR / (
            f"{uuid4().hex}{extension}"
        )

        shutil.copy2(source, destination)

        return destination.relative_to(BASE_DIR).as_posix()

    def get_form_data(self) -> Recipe | None:
        """Проверяет введённые данные и создаёт объект Recipe.
        
        Returns:
            Объект Recipe при корректном заполнении или None, если проверка не пройдена.
        
        Raises:
            OSError: Если при сохранении фотографии возникла ошибка файловой системы.
            ValueError: Если формат фотографии не поддерживается.
        """

        name = self.name_entry.get().strip()
        category = self.category_input.get().strip()

        ingredients = self.ingredients_text.get(
            "1.0", "end"
        ).strip()

        instructions = self.instructions_text.get(
            "1.0", "end"
        ).strip()

        if not name:
            messagebox.showwarning(
                "Проверка данных",
                "Введите название блюда."
            )
            return None

        if category not in CATEGORIES:
            messagebox.showwarning(
                "Проверка данных",
                "Выберите категорию."
            )
            return None

        if not ingredients:
            messagebox.showwarning(
                "Проверка данных",
                "Введите ингредиенты."
            )
            return None

        if not instructions:
            messagebox.showwarning(
                "Проверка данных",
                "Введите инструкцию приготовления."
            )
            return None

        image_path = self.save_image()

        return Recipe(
            id=self.selected_id,
            name=name,
            category=category,
            ingredients=ingredients,
            instructions=instructions,
            image_path=image_path
        )

    def add(self) -> None:
        """Проверяет форму и добавляет новый рецепт в базу данных.
        
        Показывает сообщение об успехе или об ошибке операции.
        """

        try:
            recipe = self.get_form_data()

            if recipe is None:
                return

            add_recipe(recipe)

            messagebox.showinfo(
                "Успех",
                "Рецепт успешно добавлен!"
            )

            self.clear_form()
            self.refresh_recipes()

        except (OSError, ValueError, sqlite3.Error) as error:
            messagebox.showerror("Ошибка", str(error))

        except Exception as error:
            messagebox.showerror(
                "Непредвиденная ошибка",
                str(error)
            )

    def edit(self) -> None:
        """Проверяет форму и сохраняет изменения выбранного рецепта."""

        if self.selected_id is None:
            messagebox.showwarning(
                "Внимание",
                "Сначала выберите рецепт."
            )
            return

        try:
            recipe = self.get_form_data()

            if recipe is None:
                return

            update_recipe(recipe)

            messagebox.showinfo(
                "Успех",
                "Рецепт успешно обновлён!"
            )

            self.clear_form()
            self.refresh_recipes()

        except (OSError, ValueError, sqlite3.Error) as error:
            messagebox.showerror("Ошибка", str(error))

        except Exception as error:
            messagebox.showerror(
                "Непредвиденная ошибка",
                str(error)
            )

    def remove(self) -> None:
        """Запрашивает подтверждение и удаляет выбранный рецепт из базы."""

        if self.selected_id is None:
            messagebox.showwarning(
                "Внимание",
                "Выберите рецепт для удаления."
            )
            return

        answer = messagebox.askyesno(
            "Подтверждение",
            "Вы действительно хотите удалить рецепт?"
        )

        if not answer:
            return

        try:
            delete_recipe(self.selected_id)

            messagebox.showinfo(
                "Успех",
                "Рецепт удалён!"
            )

            self.clear_form()
            self.refresh_recipes()

        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Ошибка", str(error))

        except Exception as error:
            messagebox.showerror(
                "Непредвиденная ошибка",
                str(error)
            )

    def clear_fields(self) -> None:
        """Очищает текстовые поля и сбрасывает выбранную категорию."""

        self.name_entry.delete(0, "end")
        self.category_input.set("")

        self.ingredients_text.delete(
            "1.0", "end"
        )

        self.instructions_text.delete(
            "1.0", "end"
        )

    def clear_form(self) -> None:
        """Полностью сбрасывает форму, выбранный рецепт и фотографию."""

        self.selected_id = None
        self.selected_image = ""
        self.preview_image = None

        self.clear_fields()

        self.image_label.config(
            image="",
            text="Фото не выбрано"
        )


def main() -> None:
    """Создаёт базу данных и запускает графическое приложение."""

    try:
        initialize_database()

        root = tk.Tk()
        RecipeApp(root)

        root.mainloop()

    except sqlite3.Error as error:
        print(f"Ошибка базы данных: {error}")
        messagebox.showerror(
            "Ошибка базы данных",
            str(error)
        )

    except Exception as error:
        print(f"Ошибка запуска: {error}")
        messagebox.showerror(
            "Ошибка запуска",
            str(error)
        )


if __name__ == "__main__":
    main()
