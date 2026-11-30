# Label Management System — Backend

A REST API for a label printing and traceability system developed for a real coffee shop operation.

It replaces handwritten expiration labels with standardized, automatically calculated, and fully traceable labels.

**Frontend Repository:** [frontend-coisadevo](https://github.com/LucasCarreiro001/frontend-coisadevo)

---

## 📌 The Problem

Before this system, every prepared item (sauces, creams, fillings, doughs, etc.) was labeled manually.

Employees had to write down the product name, preparation date, and expiration date, calculating expiration times themselves.

This resulted in:

- Inconsistent information.
- Illegible handwriting.
- Expiration date calculation mistakes.
- No record of who prepared each item.

## 🚀 Features

- **Authentication:** JWT authentication with two access levels (`funcionario` and `admin`).
- **Product Catalog:** Products organized by category (bakery, confectionery, drinks, and food).
- **Soft Delete:** Products can be deactivated without losing historical label records.
- **Automatic Expiration Calculation:** Per-product rules based on hours or days, calculated from the exact handling time or until the end of the day.
- **Label Generation:** Includes product name, responsible employee, handling date/time, expiration date, storage condition, and standard portion.
- **Thermal Printing:** ZPL-based printing through an Elgin L42 Pro printer.
- **Traceability:** Complete history of generated labels, filterable by product and date range.

---

## 📊 Business Impact

The system was designed to solve an actual operational problem in the coffee shop.

| Metric | Before | After |
|---|---|---|
| Time to label | ~15 seconds per label | ~10 seconds for the entire batch |
| Typos and invented information | Frequent | None |
| Expiration date | Calculated manually | Automatically calculated |
| Legibility | Depended on handwriting | Standardized |

**Key improvement:** Label generation takes approximately 10 seconds for an entire batch, whether it contains 1 or 20 labels.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Main programming language |
| FastAPI | REST API framework |
| SQLAlchemy ORM | Database interaction |
| PostgreSQL | Production database (Railway) |
| SQLite | Local development database |
| JWT (python-jose) | Authentication |
| bcrypt | Password hashing |
| ZPL | Thermal printer communication |

---

## 🏗️ Architecture

```text
        Browser (Mobile or Desktop)
                   │
               HTTPS + JWT
                   │
                   ▼
              FastAPI
                   │
                   ▼
              SQLAlchemy
                   │
            ┌──────┴──────┐
            ▼             ▼
        PostgreSQL     SQLite
        (Production)   (Local)

                   │
                   ▼
              ZPL Generator
                   │
                   ▼
          Thermal Printer
             Elgin L42 Pro
```

---

## 📁 Project Structure

```text
backend/
│
├── main.py              # Routes and application setup (CORS, dependencies)
├── database.py          # Engine and session configuration
├── models.py            # SQLAlchemy models: users, products, labels
├── schemas.py           # Pydantic input and output schemas
├── auth.py              # Password hashing, JWT, and role verification
├── calculo_validade.py  # Expiration calculation logic
├── impressora.py        # ZPL generation and printer communication
├── criar_tabelas.py     # Database table creation
└── criar_admin.py       # Initial admin user creation
```

---

## 🗄️ Data Model

### `usuarios`

| Field | Description |
|---|---|
| name | User's name |
| email | Unique email address |
| password | Hashed password |
| role | Access level (`funcionario` or `admin`) |

### `produtos`

| Field | Description |
|---|---|
| name | Product name |
| category | Product category |
| expiration value | Expiration duration |
| expiration unit | Hours or days |
| expiration rule | `padrao` or `fim_do_dia` |
| storage condition | Required storage condition |
| standard portion | Optional standard portion |
| active | Product activation status |

### `etiquetas`

| Field | Description |
|---|---|
| product | Associated product |
| user | Employee responsible for handling |
| handling timestamp | Exact handling date and time |
| calculated expiration | Automatically calculated expiration |
| storage condition | Storage condition at printing time |
| quantity | Number of labels generated |

### Database Integrity

Business rules are enforced directly in the database through `CHECK` constraints, not only in application code.

These constraints validate:

- User roles.
- Product categories.
- Expiration units.
- Storage conditions.

Each label also stores a snapshot of the storage condition at printing time. This ensures that editing a product later does not modify historical records.

---

## ⏱️ Expiration Rules

The system supports two expiration calculation methods:

| Rule | Behavior |
|---|---|
| `padrao` | Adds the expiration duration to the exact handling time, preserving the hour. |
| `fim_do_dia` | Adds the expiration duration and sets the final expiration time to 23:59:59 of that day. |

**Example:**

- `padrao`: A product handled at 15:00 with a 3-day expiration expires at 15:00 three days later.
- `fim_do_dia`: The expiration is adjusted to 23:59:59 of the calculated expiration day.

---

## 🔌 API Overview

### Authentication

| Method | Route | Access | Description |
|---|---|---|---|
| POST | `/login` | Public | Returns a JWT |

### Users

| Method | Route | Access | Description |
|---|---|---|---|
| POST | `/usuarios` | Admin | Create a user |
| GET | `/usuarios` | Admin | List users (password hashes are never exposed) |

### Products

| Method | Route | Access | Description |
|---|---|---|---|
| GET | `/produtos` | Authenticated | List active products |
| GET | `/produtos/buscar?nome=` | Authenticated | Case-insensitive search by name |
| GET | `/produtos/categoria/{categoria}` | Authenticated | List products by category |
| GET | `/produtos/{id}/validade` | Authenticated | Preview calculated expiration |
| POST | `/produtos` | Admin | Create a product |
| PUT | `/produtos/{id}` | Admin | Edit a product |
| DELETE | `/produtos/{id}` | Admin | Deactivate a product (soft delete) |

### Labels

| Method | Route | Access | Description |
|---|---|---|---|
| POST | `/etiquetas/gerar` | Authenticated | Generate and register a label |
| GET | `/etiquetas` | Authenticated | Retrieve label history |

**Label history filters:**

- `produto_id`
- `data_inicio`
- `data_fim`

### Interactive API Documentation

The API provides interactive documentation through Swagger UI:

- `/docs` — Swagger UI

---

## 🔐 Security

Security measures implemented in the API:

- **Password Hashing:** Passwords are hashed using bcrypt and are never returned by the API.
- **JWT Authentication:** Tokens include expiration, user ID, and access role.
- **Role-Based Access Control:** FastAPI dependencies enforce permissions based on user roles.
- **Data Protection:** Separate Pydantic schemas for input and output prevent sensitive fields from being exposed.
- **Login Protection:** Generic error messages prevent attackers from discovering valid email addresses.
- **Environment Variables:** Secrets are loaded from environment variables and never committed to the repository.

---

## ⚙️ Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/LucasCarreiro001/backend-coisadevo
cd backend
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Linux / macOS:**

```bash
source .venv/bin/activate
```

**Windows:**

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
SECRET_KEY=your-long-random-secret

# DATABASE_URL is optional.
# Without it, the application uses a local SQLite database.
```

### 5. Initialize the database

Create the tables and the first admin user:

```bash
python criar_tabelas.py
python criar_admin.py
```

### 6. Start the server

```bash
uvicorn main:app --reload
```

The API will be available at:

- **API:** http://127.0.0.1:8000
- **Documentation:** http://127.0.0.1:8000/docs

---

## ☁️ Deployment

The API is deployed on **Railway**, using a managed PostgreSQL database.

Production environment variables:

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `SECRET_KEY` | Secret key used for JWT authentication |

The application automatically converts the `postgres://` prefix to the format required for SQLAlchemy compatibility.

---

## 🎯 Project Purpose

This project demonstrates the practical application of backend development to solve a real business problem.

It combines API development, database modeling, authentication, business logic, data integrity, and hardware integration into a single operational system.

**Built with Python, FastAPI, and PostgreSQL.**
