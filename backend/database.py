from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=not DATABASE_URL.startswith("sqlite"),
)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema_updates(target_engine=None):
    active_engine = target_engine or engine
    inspector = inspect(active_engine)
    if "users" in inspector.get_table_names():
        columns = {col["name"] for col in inspector.get_column_names("users")} if hasattr(inspector, "get_column_names") else {col["name"] for col in inspector.get_columns("users")}
        if "default_budget" not in columns:
            with active_engine.begin() as conn:
                conn.execute(text("ALTER TABLE users ADD COLUMN default_budget FLOAT"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
