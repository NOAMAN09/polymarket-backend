# polymarket-backend

FastAPI backend for the prediction markets application.

Handles authentication, market data, orders, wallet management, profiles, follows, comments, notifications, recommendations, and the social feed.

Built with FastAPI and DuckDB.

## Quick Start

### Requirements

* Python 3.12+
* uv

### Install dependencies

```bash
uv sync
```

### Environment variables

Create a `.env` file in the project root:

```env
SECRET_KEY=
PRIVY_APP_ID=
PRIVY_APP_SECRET=
DFLOW_API_KEY=
PORT=3000
```

Required:

* `SECRET_KEY`

Recommended:

* `DFLOW_API_KEY` (required for market syncing)

Additional configuration can be found in `app/core/config.py`.

### Run locally

```bash
uv run python main.py
```

Or with Uvicorn:

```bash
uv run uvicorn main:app --reload --port 3000
```

API documentation:

```text
http://localhost:3000/docs
```

---

## API Overview

All endpoints are available under:

```text
/api
```

### Response format

Successful responses:

```json
{
  "success": true,
  "data": {}
}
```

Error responses:

```json
{
  "success": false,
  "error": "something went wrong"
}
```

### Authentication

Most endpoints require a Bearer token.

Available auth endpoints:

```text
POST /api/auth/signup
POST /api/auth/login
POST /api/auth/refresh
```

Privy wallet authentication is also supported.

---

## Route Groups

| Route                  | Description                            |
| ---------------------- | -------------------------------------- |
| `/api/auth`            | Authentication and user sessions       |
| `/api/markets`         | Markets, categories, and trending data |
| `/api/orders`          | Order placement and history            |
| `/api/wallet`          | Wallet balances and transactions       |
| `/api/comments`        | Market comments                        |
| `/api/notifications`   | User notifications                     |
| `/api/recommendations` | Market recommendations                 |
| `/api/profiles`        | User profiles and search               |
| `/api/follows`         | Follow system and suggestions          |
| `/api/feed`            | Social activity feeds                  |
| `/api/moderation`      | Reports and moderation tools           |

---

## Pagination

Different endpoints use different pagination strategies.

### Page-based

```text
?page=1&limit=20
```

Used by:

* `GET /api/markets`
* `GET /api/orders/history`

### Offset-based

```text
?limit=20&offset=0
```

Used by:

* `GET /api/profiles/search`
* `GET /api/follows/{user_id}/followers`
* `GET /api/follows/{user_id}/following`
* `GET /api/moderation/reports`

### Cursor-based

```text
?cursor=<nextCursor>&limit=20
```

Used by:

* `GET /api/feed/social`
* `GET /api/feed/me`
* `GET /api/feed/user/{user_id}`

Most endpoints support a maximum limit of `100`.

---

## Project Structure

```text
app/
├── routers/       # API route handlers
├── services/      # Business logic
├── repositories/  # Database access
├── models/        # Pydantic schemas
└── core/          # Config, auth, exceptions

main.py            # Application entrypoint
```

---

## Development Notes

* The backend uses `snake_case` internally.
* API responses are automatically converted to `camelCase` for frontend compatibility.
* DuckDB is used as the primary datastore and is initialized automatically on startup.
* New users receive an initial balance of `1000.0`.
* CORS is configured for development and should be restricted before production deployment.

---

## Tests

Run the verification suite:

```bash
uv run python tests/verification.py
```

To verify DFlow connectivity:

```bash
uv run python test_dflow_connection.py
```
