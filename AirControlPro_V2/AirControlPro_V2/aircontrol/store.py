import sqlite3
from pathlib import Path
from contextlib import closing
class Store:
    def __init__(self,path=None):
        self.path=path or Path(__file__).resolve().parents[1]/'events.db'
        with closing(sqlite3.connect(self.path)) as c:
            c.execute('CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, time TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT, detail TEXT)'); c.commit()
    def add(self,kind,detail):
        with closing(sqlite3.connect(self.path)) as c:
            c.execute('INSERT INTO events(kind,detail) VALUES (?,?)',(kind,detail)); c.commit()
    def recent(self):
        with closing(sqlite3.connect(self.path)) as c: return c.execute('SELECT time,kind,detail FROM events ORDER BY id DESC LIMIT 30').fetchall()
