# IdentityCore

Система аутентификации и авторизации (Identity Service) по дисциплине «Микросервисная архитектура».

Исполнители: Завьялова Анастасия, Матросова Раиса.

## Стек

- **Python 3.11+**
- **FastAPI** (async/await)
- **PostgreSQL** + **SQLAlchemy 2.0 (async)** + asyncpg
- **Redis** (redis.asyncio) для сессий и временных кодов
- **SMTP Yandex** (aiosmtplib) для отправки email
- **httpx** для синхронных межсервисных REST-вызовов
- **Docker / Docker Compose**
- **Pytest + httpx** для тестов

## Архитектура

Три независимых микросервиса, общающихся по HTTP. Каждый сервис владеет
своими данными; прямого доступа к чужим хранилищам нет.

<img width="1320" height="727" alt="схема" src="https://github.com/user-attachments/assets/ff41c087-d1fc-49a9-b67f-a28bece92cd7" />

### Сервисы и владение данными

- **Auth Service** (`auth_service`, порт 8001)
  - **Auth Controller** (`app/api/auth_routes.py`) — REST для login/logout/refresh/session validation.
  - **Session Token Service** (`app/services/session_service.py`) — Redis (DB 0): `SETEX`, `GET`, `DEL`, методы `create_session`, `validate_token`.
  - **Не имеет доступа к PostgreSQL.** Учётные данные проверяет через account_service.
  - Не отправляет email.
- **Account Service** (`account_service`, порт 8002)
  - **Account Service** (`app/services/account_service.py`) — бизнес-логика аккаунтов (register, authenticate, update).
  - **Account Repository** (`app/repositories/account_repository.py`) — PostgreSQL (таблицы `users`, `contacts`) через SQLAlchemy 2.0.
  - **Redis DB 1** (`ACCOUNT_REDIS_URL`) — только собственные временные данные (reset-токены, коды верификации).
  - Письма отправляет **через notification_service**, а не напрямую.
  - При смене пароля отзывает сессии через auth_service (internal API).
- **Notification Service** (`notification_service`, порт 8003)
  - **Email Adapter ACL** (`app/email_adapter.py`) — единственное место интеграции с Yandex SMTP, метод `send_verification_code(email, code)`.
  - Доступен только для внутренних вызовов (заголовок `X-Internal-Token`).

### Модель токена

Клиент получает **opaque session-токен** (используется как `Bearer`). Токен хранится
в Redis как `session:{token}`. Другие сервисы валидируют его через
`POST /internal/introspect` в auth_service. JWT в системе не используется.

## Роли

- **Visitor** — регистрация, логин, запрос сброса пароля.
- **Participant** — после подтверждения email (авто-переход `visitor -> participant`): логин, `GET/PUT /profile`.
- **Support** — сброс пароля админом (`POST /admin/reset-password`). Роль создаётся/назначается через CLI:
  ```bash
  docker compose exec account-service python -m account_app.cli create-support \
    --email support@example.com --password 'StrongPass123!'
  ```

## Структура проекта

```text
IdentityCore/
├── auth_service/auth_app/
│   ├── api/auth_routes.py          ← Auth Controller (публичные эндпоинты)
│   ├── services/
│   │   ├── auth_service.py         ← Auth Service (оркестрация login/logout)
│   │   └── session_service.py      ← Session Token Service (Redis: SETEX/GET/DEL)
│   └── clients/account_client.py   ← HTTP-клиент к Account Service
│
├── account_service/account_app/
│   ├── api/account_routes.py       ← Account Controller (регистрация, профиль, reset)
│   ├── services/account_service.py ← Account Service (бизнес-логика, вызовы ACL)
│   ├── repositories/
│   │   └── account_repository.py   ← Account Repository (SQL: SELECT/INSERT/UPDATE)
│   └── clients/
│       ├── notification_client.py  ← HTTP-клиент к Notification Service (ACL)
│       └── auth_client.py          ← HTTP-клиент к Auth Service (revoke sessions)
│
├── notification_service/notification_app/
│   ├── email_adapter.py            ← Email Adapter ACL (SMTP Яндекс)
│   └── routes.py                   ← Internal API для отправки писем
│
├── shared/app/
│   ├── models.py                   ← User, Contact (PostgreSQL таблицы)
│   ├── schemas.py                  ← Pydantic схемы (Request/Response)
│   ├── database.py                 ← SQLAlchemy 2.0 async engine
│   ├── redis_client.py             ← Redis connection pool
│   ├── security.py                 ← bcrypt, JWT, session tokens
│   └── exceptions.py               ← HTTPException обёртки
│
└── docker-compose.yml              ← Postgres, Redis, 3 сервиса
```


## Запуск (Docker Compose)

1. Скопируйте переменные окружения и заполните SMTP-настройки Yandex (`SMTP_USER`, `SMTP_PASSWORD`):
   ```bash
   cp .env.example .env
   ```
2. Запустите проект:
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
- `POST /login` — вход (email + password), создаёт сессию в Redis и возвращает session-токен.
- `POST /logout` — выход (удаление сессии).
- `POST /logout-all` — выход со всех устройств.
- `GET /me` — текущий пользователь по сессии (данные берутся из account_service).
- `POST /refresh` — продление сессии.

### Account Service (http://localhost:8002)
- `POST /register` — регистрация (Visitor).
- `GET /profile` — профиль текущего пользователя.
- `PUT /profile` — обновление профиля.
- `POST /request-password-reset` — запрос сброса пароля.
- `POST /confirm-password-reset` — подтверждение сброса пароля.
- `POST /admin/reset-password` — сброс пароля админом (роль Support).
- `POST /request-verification` — запрос кода подтверждения email.
- `POST /confirm-verification` — подтверждение email кодом (повышает Visitor до Participant).

### Notification Service (http://localhost:8003, только internal)
- `POST /notifications/send-verification-code`
- `POST /notifications/send-password-reset`
- `POST /notifications/send-password-changed`

### Внутренние (service-to-service, требуют `X-Internal-Token`)
- Auth: `POST /internal/introspect`, `POST /internal/sessions/revoke/{user_id}`
- Account: `POST /internal/authenticate`, `GET /internal/users/{user_id}`

### Исключения
- AuthenticationError	401 + WWW-Authenticate: Bearer
- AuthorizationError	403
- NotFoundError	404
- ConflictError	409
- ValidationError	422
- TokenError	401 + WWW-Authenticate: Bearer
- ServiceUnavailableError	503
- UpstreamServiceError	502

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | PostgreSQL (account_service) |
| `REDIS_URL` | Redis DB 0 — сессии (auth_service) |
| `ACCOUNT_REDIS_URL` | Redis DB 1 — коды/токены (account_service) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Время жизни сессии (единый источник TTL) |
| `INTERNAL_API_TOKEN` | Общий секрет для внутренних вызовов |
| `AUTH_SERVICE_URL` / `ACCOUNT_SERVICE_URL` / `NOTIFICATION_SERVICE_URL` | Внутренние адреса сервисов |
| `FRONTEND_URL` | База для ссылки сброса пароля |
| `SMTP_*` | Yandex SMTP (только notification_service) |

## Сценарии

1. **Регистрация:** SPA → account_service `/register` → Repository (PostgreSQL) → notification_service (код) → SMTP. Создаётся `users` + `contacts`.
2. **Вход:** SPA → auth_service `/login` → account_service `/internal/authenticate` → при успехе Session Token Service сохраняет сессию в Redis и возвращает токен.
3. **Профиль:** SPA → account_service `/profile` с токеном → account_service проверяет токен через auth_service `/internal/introspect` (Redis) → Repository.

## Полезные команды

```bash
docker compose up --build
docker compose down
docker compose logs -f auth-service
docker compose logs -f account-service
docker compose logs -f notification-service
docker compose ps
```

## Примечание по SMTP

Для Yandex нужен пароль приложения (не обычный пароль аккаунта). Порт 465, SSL включён.
Если SMTP не настроен, регистрация всё равно создаст пользователя, но письмо с кодом
не уйдёт — код можно запросить повторно через `/request-verification`.
