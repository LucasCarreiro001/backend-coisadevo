Label Management System — Backend

REST API for a label printing and traceability system built for a real coffee shop operation. It replaces handwritten expiration labels with standardized, automatically calculated, fully traceable ones.

Frontend repository: https://github.com/LucasCarreiro001/frontend-coisadevo

The problem

Before this system, every prepared item (sauces, creams, fillings, doughs) was labeled by hand. Each employee wrote the product name, the date, and calculated the expiration date in their head. The result was inconsistent information, illegible handwriting, calculation mistakes, and no record of who prepared what.

What it does
Authentication with JWT and two access levels (funcionario and admin)
Product catalog organized by category (bakery, confectionery, drinks, food), with soft delete so label history is never lost
Automatic expiration calculation based on per-product rules: duration in hours or days, counted from the exact handling time or until the end of the day
Label generation with product name, who handled it, handling date/time, expiration, storage condition, and standard portion
Thermal printing through ZPL on an Elgin L42 Pro
Full history of every label generated, filterable by product and date range
Impact in the store
	Before	After
Time to label	~15 s per label (handwritten)	~10 s for the whole batch, whether it is 1 or 20 labels
Typos and invented information	Frequent	None
Expiration date	Calculated by hand	Always correct, calculated by the system
Legibility	Depended on handwriting	Standardized
Tech stack
Python 3.13, FastAPI
SQLAlchemy ORM
PostgreSQL in production (Railway), SQLite for local development
JWT (python-jose) and bcrypt for password hashing
ZPL for the thermal printer
Architecture
Browser (mobile or desktop)
        │  HTTPS + JWT
        ▼
FastAPI  ──►  SQLAlchemy  ──►  PostgreSQL / SQLite
   │
   └──►  ZPL generator  ──►  Thermal printer (Elgin L42 Pro)
Project structure
backend/
├── main.py                # Routes and app setup (CORS, dependencies)
├── database.py            # Engine and session; picks PostgreSQL or SQLite from DATABASE_URL
├── models.py              # SQLAlchemy models: users, products, labels
├── schemas.py             # Pydantic schemas (input and output are separate on purpose)
├── auth.py                # Password hashing, JWT creation and verification, role checks
├── calculo_validade.py    # Expiration calculation, isolated and unit-testable
├── impressora.py          # ZPL generation and printer communication
├── criar_tabelas.py       # Creates the tables
└── criar_admin.py         # Creates the first admin user
Data model
usuarios: name, email (unique), password hash, role (funcionario | admin)
produtos: name, category, expiration value and unit, expiration rule (padrao | fim_do_dia), storage condition, optional standard portion, active flag
etiquetas: product, user, handling timestamp, calculated expiration, storage condition, quantity

Business rules are enforced in the database with CHECK constraints (valid roles, categories, units, and storage conditions), not only in application code. Each label stores a snapshot of the storage condition at print time, so editing a product later never rewrites history.

Expiration rules
Rule	Behavior
padrao	Handling time + value, keeping the exact hour (e.g. 3 days from 15:00 expires at 15:00)
fim_do_dia	Handling time + value, then moved to 23:59:59 of that day
API overview
Method	Route	Access	Description
POST	/login	Public	Returns a JWT
POST	/usuarios	Admin	Create a user
GET	/usuarios	Admin	List users (password hash is never exposed)
GET	/produtos	Authenticated	List active products
GET	/produtos/buscar?nome=	Authenticated	Case-insensitive search by name
GET	/produtos/categoria/{categoria}	Authenticated	List products in a category
GET	/produtos/{id}/validade	Authenticated	Preview the calculated expiration
POST	/produtos	Admin	Create a product
PUT	/produtos/{id}	Admin	Edit a product
DELETE	/produtos/{id}	Admin	Deactivate a product (soft delete)
POST	/etiquetas/gerar	Authenticated	Generate and register a label
GET	/etiquetas	Authenticated	History, filterable by produto_id, data_inicio, data_fim

Interactive documentation is available at /docs (Swagger UI).

Security
Passwords hashed with bcrypt and never returned by the API
JWT with expiration; the user id and role travel inside the token
Role-based access control through FastAPI dependencies
Separate Pydantic schemas for input and output, so sensitive fields never leak
Generic error message on failed login, so valid emails cannot be discovered
Secrets loaded from environment variables, never committed
Running locally
bash
git clone <this-repo-url>
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

Create a .env file:

SECRET_KEY=your-long-random-secret
# DATABASE_URL is optional: without it the app uses a local SQLite file

Create the tables and the first admin, then start the server:

bash
python criar_tabelas.py
python criar_admin.py
uvicorn main:app --reload

The API will be available at http://127.0.0.1:8000 and the docs at http://127.0.0.1:8000/docs.

Deployment

The API is deployed on Railway with a managed PostgreSQL database. Set DATABASE_URL and SECRET_KEY as environment variables on the service. The postgres:// prefix is converted automatically for SQLAlchemy compatibility.
