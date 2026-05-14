import os, tempfile, pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def db_session():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.environ["DB_PATH"] = path
    # reimport to bind to fresh DB path
    from importlib import reload
    from app import db, models
    reload(db); reload(models)
    db.init_db()
    sess = db.SessionLocal()
    yield sess
    sess.close()
    os.unlink(path)
