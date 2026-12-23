import os

from sqlmodel import Session, SQLModel, create_engine

# SQLite by default. Set DATABASE_URL to use another database.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./papiprints.db")

# FastAPI answers requests on several threads, which SQLite blocks unless told otherwise.
options = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=options)


def init_db():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
