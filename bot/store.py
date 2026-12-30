"""Points + referrals SQLite."""
import sqlite3, os, threading
_lock=threading.Lock()
def db(path=None):
    p=path or os.environ.get("JABAR_DB","jabar_telegram.db")
    c=sqlite3.connect(p); c.row_factory=sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY, username TEXT, points INTEGER DEFAULT 0,
      referred_by INTEGER, persona TEXT DEFAULT 'default', vip INTEGER DEFAULT 0)""")
    c.commit(); return c

def ensure_user(c, uid, username=None, ref=None):
    with _lock:
        row=c.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()
        if row: return dict(row), False
        bonus=0
        if ref and ref!=uid:
            r=c.execute("SELECT id FROM users WHERE id=?",(ref,)).fetchone()
            if r:
                c.execute("UPDATE users SET points=points+50 WHERE id=?",(ref,)); bonus=20
        c.execute("INSERT INTO users(id,username,points,referred_by) VALUES(?,?,?,?)",
                  (uid,username,10+bonus,ref if bonus else None)); c.commit()
        return dict(c.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()), True

def add_points(c, uid, n):
    with _lock:
        c.execute("UPDATE users SET points=points+? WHERE id=?",(n,uid)); c.commit()
    return c.execute("SELECT points FROM users WHERE id=?",(uid,)).fetchone()[0]

def set_persona(c, uid, persona):
    with _lock:
        c.execute("UPDATE users SET persona=? WHERE id=?",(persona,uid)); c.commit()

def stats(c):
    return {"users":c.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "points":c.execute("SELECT COALESCE(SUM(points),0) FROM users").fetchone()[0]}
