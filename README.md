# BookStore Flask Project

Учебный веб-проект книжного магазина на Flask.

## Что умеет приложение

- регистрация и вход пользователей
- просмотр каталога книг
- просмотр карточки книги
- добавление книг в корзину
- изменение количества и удаление книг из корзины
- оформление заказа
- просмотр своих заказов
- отзывы к книгам
- автоматическое создание и заполнение базы данными из JSON

## Стек

- Python 3.10+
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite

## Как запустить

### 1. Создайте и активируйте виртуальное окружение

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Установите зависимости

```bash
pip install -r requirements.txt
```

### 3. При необходимости настройте переменные окружения

Скопируйте `.env.example` и задайте свои значения.

### 4. Запустите проект

```bash
python run.py
```

### 5. Откройте в браузере

```text
http://127.0.0.1:5000
```

## База данных

Используется SQLite. База создаётся автоматически при первом запуске.
Если в базе ещё нет книг, каталог автоматически загружается из файла `books_catalog(1).json`.

## Структура проекта

```text
bookstore_project/
├── app/
│   ├── static/
│   ├── templates/
│   ├── __init__.py
│   ├── models.py
│   └── routes.py
├── instance/
├── books_catalog(1).json
├── config.py
├── requirements.txt
├── run.py
└── README.md
```