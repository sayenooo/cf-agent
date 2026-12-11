"""Local SQLite session index and immutable execution records."""
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

def now():
    return datetime.now(timezone.utc).isoformat()

def encode(value):
    return json.dumps(value,ensure_ascii=False)

class Store:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.path=self.root/"workspace.sqlite3"
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS sessions(
                  id TEXT PRIMARY KEY, url TEXT NOT NULL, created TEXT NOT NULL,
                  updated TEXT NOT NULL, draft TEXT NOT NULL DEFAULT '{}');
                CREATE TABLE IF NOT EXISTS executions(
                  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id),
                  kind TEXT NOT NULL, created TEXT NOT NULL, language TEXT NOT NULL,
                  source TEXT NOT NULL, result TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS execution_session ON executions(session_id,id);
                CREATE TABLE IF NOT EXISTS snapshots(
                  id INTEGER PRIMARY KEY AUTOINCREMENT, handle TEXT NOT NULL, created TEXT NOT NULL,
                  report TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                PRAGMA user_version=1;
            """)
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=5)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()
    def register(self,sid,url):
        stamp=now()
        with self.connect() as db:
            db.execute("INSERT INTO sessions(id,url,created,updated) VALUES(?,?,?,?)",(sid,url,stamp,stamp))
            db.execute("INSERT OR REPLACE INTO settings VALUES('active',?)",(sid,))
    def active(self):
        with self.connect() as db:
            r=db.execute("SELECT value FROM settings WHERE key='active'").fetchone()
            return r["value"] if r else None
    def get(self,sid):
        if not isinstance(sid,str) or not re.fullmatch(r"[0-9a-f]{32}",sid):
            raise ValueError("Invalid workspace ID")
        with self.connect() as db:
            r=db.execute("SELECT * FROM sessions WHERE id=?",(sid,)).fetchone()
        if r is None:
            raise ValueError("Unknown workspace")
        return dict(r,draft=json.loads(r["draft"]))
    def list(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("""SELECT s.id,s.url,s.created,s.updated,
                (SELECT COUNT(*) FROM executions e WHERE e.session_id=s.id) AS runs
                FROM sessions s ORDER BY updated DESC,id LIMIT 100""")]
    def select(self,sid):
        self.get(sid)
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES('active',?)",(sid,))
    def save(self,sid,draft):
        self.get(sid)
        with self.connect() as db:
            db.execute("UPDATE sessions SET draft=?,updated=? WHERE id=?",(encode(draft),now(),sid))
    def record(self,sid,kind,language,source,result):
        with self.connect() as db:
            db.execute("INSERT INTO executions(session_id,kind,created,language,source,result) VALUES(?,?,?,?,?,?)",
                       (sid,kind,now(),language,source,encode(result)))
            db.execute("UPDATE sessions SET updated=? WHERE id=?",(now(),sid))
    def runs(self,sid):
        with self.connect() as db:
            rows=db.execute("SELECT id,kind,created,language,result FROM executions WHERE session_id=? ORDER BY id DESC LIMIT 50",(sid,))
            return [dict(id=r["id"],kind=r["kind"],created=r["created"],language=r["language"],
                         status=json.loads(r["result"]).get("status","GENERATED")) for r in rows]
    def execution(self,sid,rid):
        with self.connect() as db:
            r=db.execute("SELECT * FROM executions WHERE session_id=? AND id=?",(sid,rid)).fetchone()
        if r is None:
            raise ValueError("Unknown execution")
        return dict(r,result=json.loads(r["result"]))
    def snapshot(self,report):
        with self.connect() as db:
            db.execute("INSERT INTO snapshots(handle,created,report) VALUES(?,?,?)",
                       (report["handle"],now(),encode(report)))
    def latest_snapshot(self):
        with self.connect() as db:
            r=db.execute("SELECT report FROM snapshots ORDER BY id DESC LIMIT 1").fetchone()
        return json.loads(r["report"]) if r else None
