"""
Kitablar API-si (Flask + SQLite)

İşə salmaq:  python app.py
Ünvan:       http://127.0.0.1:5000
Sənədlər:    http://127.0.0.1:5000/docs

Qeyd: POST, PUT, DELETE üçün sorğu başlığında API açarı lazımdır:
      X-API-Key: kitab123
"""
import os
import sqlite3
from functools import wraps

import requests
from flask import Flask, jsonify, request, g

app = Flask(__name__)
app.json.ensure_ascii = False  # Azərbaycan hərfləri düzgün görünsün

app.config["DATABASE"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "books.db")
API_KEY = "kitab123"

SEED_BOOKS = [
    ("Əli və Nino", "Qurban Səid", "Roman", 1937, 288),
    ("Dədə Qorqud", "Xalq dastanı", "Dastan", 1500, 200),
    ("Leyli və Məcnun", "Nizami Gəncəvi", "Poema", 1188, 320),
    ("1984", "George Orwell", "Antiutopiya", 1949, 328),
    ("Kiçik Şahzadə", "Antoine de Saint-Exupéry", "Nağıl", 1943, 96),
    ("Cinayət və Cəza", "Fyodor Dostoyevski", "Roman", 1866, 671),
]


# ---------- Verilənlər bazası (SQLite) ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Cədvəli yaradır və boşdursa ilk kitabları əlavə edir."""
    db = sqlite3.connect(app.config["DATABASE"])
    db.execute(
        """CREATE TABLE IF NOT EXISTS books (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               title TEXT NOT NULL,
               author TEXT NOT NULL,
               genre TEXT NOT NULL,
               year INTEGER,
               pages INTEGER
           )"""
    )
    if db.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO books (title, author, genre, year, pages) VALUES (?, ?, ?, ?, ?)",
            SEED_BOOKS,
        )
    db.commit()
    db.close()


def row_to_dict(row):
    return dict(row) if row else None


def find_book(book_id):
    return row_to_dict(get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone())


def error(message, code):
    return jsonify({"error": message}), code


def require_api_key(f):
    """Dəyişdirən əməliyyatlar (POST/PUT/DELETE) üçün API açarı yoxlayır."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("X-API-Key") != API_KEY:
            return error("API açarı səhvdir və ya yoxdur (X-API-Key başlığı)", 401)
        return f(*args, **kwargs)
    return wrapper


# ---------- Endpoint-lər ----------
@app.get("/")
def home():
    return jsonify({
        "api": "Kitablar API-si",
        "version": "2.0",
        "docs": "/docs",
        "endpoints": ["/books", "/books/<id>", "/books/<id>/info"],
    })


@app.get("/books")
def get_books():
    sql, params = "SELECT * FROM books WHERE 1=1", []
    if request.args.get("genre"):
        sql += " AND LOWER(genre) = LOWER(?)"
        params.append(request.args["genre"])
    if request.args.get("author"):
        sql += " AND LOWER(author) LIKE LOWER(?)"
        params.append(f"%{request.args['author']}%")
    if request.args.get("search"):
        sql += " AND LOWER(title) LIKE LOWER(?)"
        params.append(f"%{request.args['search']}%")
    sql += " ORDER BY id"
    rows = [dict(r) for r in get_db().execute(sql, params).fetchall()]
    return jsonify({"count": len(rows), "data": rows})


@app.get("/books/<int:book_id>")
def get_book(book_id):
    book = find_book(book_id)
    if not book:
        return error("Kitab tapılmadı", 404)
    return jsonify(book)


@app.post("/books")
@require_api_key
def add_book():
    data = request.get_json(silent=True) or {}
    missing = [f for f in ("title", "author", "genre") if f not in data]
    if missing:
        return error(f"Çatışmayan sahələr: {', '.join(missing)}", 400)
    db = get_db()
    cur = db.execute(
        "INSERT INTO books (title, author, genre, year, pages) VALUES (?, ?, ?, ?, ?)",
        (data["title"], data["author"], data["genre"], data.get("year"), data.get("pages")),
    )
    db.commit()
    return jsonify(find_book(cur.lastrowid)), 201


@app.put("/books/<int:book_id>")
@require_api_key
def update_book(book_id):
    book = find_book(book_id)
    if not book:
        return error("Kitab tapılmadı", 404)
    data = request.get_json(silent=True) or {}
    for key in ("title", "author", "genre", "year", "pages"):
        if key in data:
            book[key] = data[key]
    db = get_db()
    db.execute(
        "UPDATE books SET title=?, author=?, genre=?, year=?, pages=? WHERE id=?",
        (book["title"], book["author"], book["genre"], book["year"], book["pages"], book_id),
    )
    db.commit()
    return jsonify(book)


@app.delete("/books/<int:book_id>")
@require_api_key
def delete_book(book_id):
    book = find_book(book_id)
    if not book:
        return error("Kitab tapılmadı", 404)
    db = get_db()
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    return jsonify({"message": f"{book['title']} silindi"})


@app.get("/books/<int:book_id>/info")
def book_info(book_id):
    """Kitabın adı ilə xarici Open Library API-sinə (açar tələb etmir) müraciət edir."""
    book = find_book(book_id)
    if not book:
        return error("Kitab tapılmadı", 404)
    try:
        r = requests.get(
            "https://openlibrary.org/search.json",
            params={"title": book["title"], "limit": 1},
            timeout=10,
        )
        r.raise_for_status()
        docs = r.json().get("docs", [])
    except requests.RequestException:
        return error("Əlavə məlumat alınmadı (internet və ya xarici API xətası)", 502)
    if not docs:
        return error("Open Library-də tapılmadı", 404)
    d = docs[0]
    return jsonify({
        "title": book["title"],
        "open_library_title": d.get("title"),
        "authors": d.get("author_name"),
        "first_publish_year": d.get("first_publish_year"),
        "edition_count": d.get("edition_count"),
    })


# ---------- Sənədləşdirmə səhifəsi ----------
DOCS_HTML = """<!DOCTYPE html>
<html lang="az"><head><meta charset="utf-8"><title>Kitablar API sənədləri</title>
<style>
 body{font-family:Segoe UI,Arial,sans-serif;max-width:900px;margin:30px auto;padding:0 16px;color:#222}
 h1{margin-bottom:4px} table{border-collapse:collapse;width:100%;margin-top:16px}
 th,td{border:1px solid #ddd;padding:8px;text-align:left;font-size:14px} th{background:#f3f3f3}
 .m{font-weight:bold;padding:2px 8px;border-radius:4px;color:#fff;font-size:12px}
 .GET{background:#2e7d32}.POST{background:#1565c0}.PUT{background:#ef6c00}.DELETE{background:#c62828}
 code,pre{background:#f6f6f6;padding:2px 6px;border-radius:4px} pre{padding:12px;overflow:auto}
</style></head><body>
<h1>📚 Kitablar API-si</h1>
<p>Versiya 2.0 · Flask + SQLite · Baza ünvanı: <code>http://127.0.0.1:5000</code></p>
<p>🔑 <b>POST, PUT, DELETE</b> üçün başlıq lazımdır: <code>X-API-Key: kitab123</code></p>
<table>
<tr><th>Metod</th><th>Ünvan</th><th>Təsvir</th><th>Açar</th></tr>
<tr><td><span class="m GET">GET</span></td><td>/books</td><td>Bütün kitablar. Filtr: <code>?genre=</code> <code>?author=</code> <code>?search=</code></td><td>Yox</td></tr>
<tr><td><span class="m GET">GET</span></td><td>/books/&lt;id&gt;</td><td>Bir kitab</td><td>Yox</td></tr>
<tr><td><span class="m POST">POST</span></td><td>/books</td><td>Yeni kitab (JSON: title, author, genre, year, pages)</td><td>Bəli</td></tr>
<tr><td><span class="m PUT">PUT</span></td><td>/books/&lt;id&gt;</td><td>Kitabı yenilə (JSON)</td><td>Bəli</td></tr>
<tr><td><span class="m DELETE">DELETE</span></td><td>/books/&lt;id&gt;</td><td>Kitabı sil</td><td>Bəli</td></tr>
<tr><td><span class="m GET">GET</span></td><td>/books/&lt;id&gt;/info</td><td>Open Library-dən əlavə məlumat (xarici API)</td><td>Yox</td></tr>
</table>
<h3>Nümunə (Postman / curl)</h3>
<pre>curl http://127.0.0.1:5000/books

curl -X POST http://127.0.0.1:5000/books ^
  -H "Content-Type: application/json" -H "X-API-Key: kitab123" ^
  -d "{\\"title\\":\\"Sehrli dağ\\",\\"author\\":\\"Thomas Mann\\",\\"genre\\":\\"Roman\\"}"</pre>
<h3>Status kodları</h3>
<p>200 OK · 201 Created · 400 səhv sorğu · 401 açar səhvdir · 404 tapılmadı · 502 xarici API xətası</p>
</body></html>"""


@app.get("/docs")
def docs():
    return DOCS_HTML


init_db()

if __name__ == "__main__":
    app.run(debug=True)
