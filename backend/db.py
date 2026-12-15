import os
from pathlib import Path
from sqlalchemy import create_engine

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "SupplyChainOS.sqlite3"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)