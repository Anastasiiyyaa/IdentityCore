# IdentityCore

Система аутентификации и авторизации (Identity Service) по дисциплине «Микросервисная архитектура».

Исполнители: Завьялова Анастасия, Матросова Раиса.

## Стек

- **Python 3.11+**
- **FastAPI** (async/await)
- **PostgreSQL** + **SQLAlchemy 2.0 (async)** + asyncpg
- **Redis** (aioredis/redis.asyncio) для сессий
- **SMTP Yandex** (aiosmtplib) для отправки email
- **Docker / Docker Compose**
- **Pytest + httpx** для тестов

## Архитектура (по схеме/заданию)

Компоненты:
- **Auth Controller / Auth Service** (`auth_service`) — REST API для login/logout/refresh/session validation.
- **Session Token Service** (`auth_service/app/services/session_service.py`) — работа с Redis (`SETEX`, `GET`, `DEL`), методы `createSession`, `validateToken`.
- **Account Service** (`account_service/app/services/account_service.py`) — бизнес-логика аккаунтов (`authenticate`, `register`, `findByEmail`, `save/update`).
- **Account Repository** (`account_service/app/repositories/account_repository.py`) — доступ к PostgreSQL (`SELECT/INSERT/UPDATE` через SQLAlchemy 2.0).
- **Email Adapter ACL** (`shared/app/email_adapter.py`, `notification_service/app/email_adapter.py`) — изоляция SMTP-интеграции, метод `sendVerificationCode(email, code)`.
- **Notification Service** (`notification_service`) — отдельный микросервис для отправки писем через Yandex SMTP.

Роли:
- **Visitor** — регистрация, логин, сброс пароля.
- **Participant** — логин, просмотр профиля (`GET /account/profile`), обновление профиля (`PUT /account/profile`).
- **Support** — админский сброс пароля (`POST /account/admin/reset-password`).

## Структура проекта

```text
IdentityCore/
├── docker-compose.yml
├── .env.example
├── README.md
├── shared/
│   ├── requirements.txt
│   └── app/
│       ├── config.py
│       ├── database.py
│       ├── redis_client.py
│       ├── models.py
│       ├── schemas.py
│       ├── security.py
│       ├── exceptions.py
│       └── email_adapter.py
├── auth_service/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── api/auth_routes.py
│       └── services/
│           ├── auth_service.py
│           └── session_service.py
├── account_service/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── api/account_routes.py
│       ├── services/account_service.py
│       └── repositories/account_repository.py
└── notification_service/
    ├── Dockerfile
    ├── requirements.txt
    └── app/
        ├── main.py
        ├── routes.py
        ├── schemas.py
        └── email_adapter.py
```

## Запуск (Docker Compose)

1. Скопируйте переменные окружения:
   ```bash
   cp .env.example .env
   ```
2. Заполните SMTP-настройки Yandex в `.env` (`SMTP_USER`, `SMTP_PASSWORD`).
3. Запустите проект:
   ```bash
   docker compose up --build
   ```

После запуска:
- Auth Service Swagger: http://localhost:8001/docs
- Account Service Swagger: http://localhost:8002/docs
- Notification Service Swagger: http://localhost:8003/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

## Основные эндпоинты

### Auth Service (http://localhost:8001)
- `POST /auth/login` — вход (email + password), создаёт сессию в Redis и возвращает JWT
- `POST /auth/logout` — выход (инвалидация сессии)
- `POST /auth/logout-all` — выход со всех устройств
- `GET /auth/me` — текущий пользователь по сессии
- `POST /auth/refresh` — продление сессии

### Account Service (http://localhost:8002)
- `POST /account/register` — регистрация (Visitor)
- `GET /account/profile` — профиль текущего пользователя (Participant/любой авторизованный)
- `PUT /account/profile` — обновление профиля
- `POST /account/request-password-reset` — запрос сброса пароля
- `POST /account/confirm-password-reset` — подтверждение сброса пароля
- `POST /account/admin/reset-password` — сброс пароля админом (роль Support)
- `POST /account/request-verification` — запрос кода подтверждения email
- `POST /account/confirm-verification` — подтверждение email кодом

### Notification Service (http://localhost:8003)
- `POST /notifications/send-verification-code` — отправка кода верификации
- `POST /notifications/send-password-reset` — отправка письма сброса пароля
- `POST /notifications/send-password-changed` — уведомление о смене пароля

## Демонстрация преподавателю (что показать)

1. **Архитектуру и схему**:
   - открыть `схема.png` и сопоставить с компонентами в коде (Auth Controller, Session Token Service, Account Service, Account Repository, Email Adapter ACL).
2. **Docker Compose**:
   - показать `docker-compose.yml` (Postgres, Redis, 3 сервиса).
   - запустить `docker compose up --build`.
   - показать `docker compose ps`.
3. **Swagger**:
   - открыть `/docs` для каждого сервиса (8001/8002/8003).
   - показать контракты эндпоинтов и схемы запросов/ответов.
4. **Сценарий аутентификации**:
   - зарегистрировать пользователя (`POST /account/register`).
   - залогиниться (`POST /auth/login`) и получить токен.
   - вызвать `GET /account/profile` и `PUT /account/profile` с Bearer token.
5. **Роли и права**:
   - показать, что `POST /account/admin/reset-password` доступен только роли `support`.
   - (для демо можно создать support-пользователя вручную в БД или через SQL).
6. **Redis-сессии**:
   - показать создание/проверку/удаление сессии (login/logout) и объяснить использование `SETEX`, `GET`, `DEL`.
7. **SMTP (Yandex)**:
   - показать конфиг в `.env` и код `Email Adapter ACL`.
   - выполнить запрос на отправку verification/reset (если SMTP настроен реально, придёт письмо).
8. **Код и слои**:
   - показать разделение на Controller/API -> Service -> Repository -> ACL.
   - показать async SQLAlchemy 2.0, Pydantic v2, type hints.

## Полезные команды

```bash
# Запуск
docker compose up --build

# Остановка
docker compose down

# Логи
docker compose logs -f auth-service
docker compose logs -f account-service
docker compose logs -f notification-service

# Проверка контейнеров
docker compose ps
```

## Примечание по SMTP

Для Yandex нужен пароль приложения (не обычный пароль аккаунта). Порт 465, SSL включён. 
Если SMTP не настроен, эндпоинты регистрации/сброса могут вернуть ошибку при попытке отправки письма. Для локальной демонстрации без реальной отправки можно временно замокать адаптер или использовать тестовый SMTP.
