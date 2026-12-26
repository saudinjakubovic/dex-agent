import sqlite3, time
from config import CONFIG
SCHEMA = "CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, tool TEXT, args TEXT, ok INTEGER, dry_run INTEGER, error TEXT, result TEXT, duration_ms INTEGER);"
class DB:
    def __init__(self):
        self.conn = sqlite3.connect(CONFIG.db_path, check_same_thread=False)
        self.conn.executescript(SCHEMA); self.conn.commit()
    def log(self, tool, args, ok, dry_run, error=None, result=None, duration_ms=0):
        c = self.conn.execute("INSERT INTO actions (ts,tool,args,ok,dry_run,error,result,duration_ms) VALUES (?,?,?,?,?,?,?,?)",
                              (time.time(), tool, str(args), int(ok), int(dry_run), error, str(result), int(duration_ms)))
        self.conn.commit(); return c.lastrowid
