# To-Do API
[![To-Do App workflow](https://github.com/Rina-an/ToDo/actions/workflows/main.yml/badge.svg)](https://github.com/Rina-an/ToDo/actions/workflows/main.yml)

Асинхронный backend-сервис для мониторинга списка задач. При каждом изменении в репозитории прогоняются тесты.

* **Backend:**
  * `Python 3.12`, `FastAPI`
* **База данных:**
  * `SQLAlchemy 2`, `SQLite`
* **Инфраструктура:**
  * `Docker`, `Docker Compose`, `Nginx`, `Gunicorn`, `GitHub Actions`

## Проект

* API: [http://localhost:8000](http://localhost:8000)
* Документация API: [http://localhost:8000/docs](http://localhost:8000/docs)
* Проверка состояния сервиса: [http://localhost:8000/health](http://localhost:8000/health)

## Возможности

- Пользователь может зарегистрироваться, авторизоваться и менять пароль.
- У задач есть статусы: `pending`, `in_progress`, `completed`, а также приоритеты `low`, `medium`, `high`, `urgent`.
- Доступна фильтрация по статусу, категории и приоритету, а также сортировка по дате создания, дедлайну, приоритету и названию.
- При создании новой задачи автоматически задается времени начала, также фиксируется время завершения для статистики.
- Доустпен прогноз длительности задачи по медиане времени выполнения завершённых задач конкретного пользователя.
- Публикация событий в Redis Pub/Sub (если Redis доступен); Redis не является обязательным для CRUD.
- Автоматическое создание SQLite-файла и таблиц при первом старте.
- Alembic-миграция, pytest-тесты, включая сквозной E2E-сценарий.
- Автоматический запуск тестов при каждом пуше в ветку main.


## Как запустить проект локально

1. `git clone https://github.com/Rina-an/ToDo.git`
2. Перейти в папку проекта `cd <pwd>/ToDo`
3. Создать виртуальное окружение `python3 -m venv venv`
4. Активировать его `source venv/bin/activate`
5. Установить зависимости `pip install -r requirements.txt`
6. Создать в корне проекта файл `.env` по образцу `.env.example`.
7. Запустить команду `mkdir -p data`
8. Запустить команду `uvicorn app.main:app --reload`


При первом запуске приложение автоматически создаст `data/todo.db` и таблицы. Для локального запуска без Redis задайте `REDIS_URL=` в `.env`.

## Быстрый запуск через Docker


1. Создать в корне проекта файл `.env` по образцу `.env.example` и задать `SECRET_KEY`.
2. Выполнить `docker compose up --build`.


SQLite хранится в Docker volume `todo_data` и переживает перезапуск контейнера.


## Миграции Alembic

Начальная миграция находится в `migrations/versions/0001_initial.py`.


1. `alembic upgrade head`
2. `alembic revision --autogenerate -m "describe change"`
3. `alembic upgrade head`


Автоматическое `create_all` удобно для первого старта и учебного запуска. Для управляемого обновления уже существующей схемы используйте Alembic; в production рекомендуется отключить `create_all` и выполнять миграции отдельным шагом деплоя.

## Тестирование

Тесты запускаются по команде `pytest`. Для запуска тестовой функции `pytest tests/test_function.py::test_function`, для запуска тестового метода `pytest tests/test_method.py::TestCalculator::test_method`.

Тесты используют отдельную SQLite in-memory базу и не изменяют локальные данные приложения.

## Основные эндпоинты

Префикс: `/api/v1`

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/auth/register` | Регистрация |
| POST | `/auth/login` | Вход, выдача пары JWT |
| POST | `/auth/refresh` | Обновление пары токенов |
| GET | `/auth/me` | Текущий пользователь |
| POST | `/auth/change-password` | Смена пароля |
| GET/POST | `/categories` | Список / создание категорий |
| PATCH/DELETE | `/categories/{id}` | Изменение / удаление категории |
| GET/POST | `/tasks` | Список / создание задач |
| GET/PATCH/DELETE | `/tasks/{id}` | Получение / изменение / удаление задачи |
| PATCH | `/tasks/{id}/status` | Изменение статуса |
| GET | `/predictions/duration` | Прогноз времени выполнения |

### Пример запросов

Регистрация:
```json
{
  "first_name": "Ivan",
  "last_name": "Ivanov",
  "username": "ivan",
  "password": "strong-password-123"
}
```

Создание задачи (передавайте access token в `Authorization: Bearer <token>`):
```json
{
  "title": "Подготовить проект",
  "description": "Реализовать API и тесты",
  "category_id": 1,
  "priority": "high",
  "due_at": "2027-01-15T18:00:00Z"
}
```

Фильтрация и сортировка:
`GET /api/v1/tasks?status=pending&category_id=1&priority=high&page=1&size=20&sort_by=due_at&sort_order=asc`

Статусы: `pending`, `in_progress`, `completed`.  
Приоритеты: `low`, `medium`, `high`, `urgent`.

## Модель данных и нормализация

- `users`: учётные данные и профиль; пароль хранится только в виде Argon2-хеша.
- `categories`: справочник категорий с владельцем; уникальность названия обеспечена в пределах пользователя.
- `tasks`: задача с внешними ключами на владельца и категорию. Категория вынесена отдельно, повторяющиеся названия не дублируются в каждой задаче.

Связи: User 1:N Category, User 1:N Task, Category 1:N Task. Атрибуты зависят от ключей, а справочные данные категорий вынесены в отдельную таблицу — структура соответствует базовым принципам 3НФ.

## Принятые решения и ограничения

1. Используется SQLite как локальная БД по условию; SQLAlchemy async позволяет при необходимости перейти на PostgreSQL заменой `DATABASE_URL`.
2. Входящие SQL-запросы формируются SQLAlchemy expression API с параметризацией, а не конкатенацией пользовательского SQL.
3. Прогноз — объяснимая статистическая baseline-модель (медиана личной истории), а не нейросеть. Для качественного прогноза нужно накопить завершённые задачи с корректным временем начала и окончания.
4. Тема интерфейса (светлая/тёмная) относится к frontend. Backend не управляет оформлением; при необходимости можно добавить пользовательскую настройку `theme` в профиль.
5. Refresh JWT в учебной версии stateless: старый refresh-токен не отзывается сервером до истечения срока. Для production стоит добавить хранение/ротацию refresh-токенов и blacklist.
6. Для production также нужны HTTPS, ограничение частоты запросов, секрет из менеджера секретов, CORS allowlist и миграции как обязательный этап деплоя.
