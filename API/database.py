import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# Obtém a URL do banco do Railway (PostgreSQL) ou usa SQLite localmente
DATABASE_URL = os.getenv("DATABASE_URL", "").strip() or "sqlite:///./database.db"

# Ajuste de compatibilidade para o SQLAlchemy caso a URL comece com "postgres://"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# SQLite exige o argumento check_same_thread; PostgreSQL não.
connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

Base = declarative_base()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
