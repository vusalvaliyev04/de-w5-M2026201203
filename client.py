"""
Client skripti: bizim API-nin endpoint-lərinə sorğu göndərir və məlumatı çıxarır.

Əvvəl başqa terminalda:  python app.py
Sonra:                    python client.py
"""
import requests

BASE = "http://127.0.0.1:5000"
HEADERS = {"X-API-Key": "kitab123"}  # POST/PUT/DELETE üçün lazımdır


def show(title, response):
    print(f"\n=== {title} ===")
    print("Status:", response.status_code)
    print(response.json())


# 1) Bütün kitablar
r = requests.get(f"{BASE}/books")
show("GET /books", r)

print("\nKitab adları və müəlliflər:")
for b in r.json()["data"]:
    print(f" - {b['title']} ({b['author']}, {b['year']})")

# 2) Filtr (janr üzrə)
show("GET /books?genre=Roman", requests.get(f"{BASE}/books", params={"genre": "Roman"}))

# 3) Bir kitab
show("GET /books/1", requests.get(f"{BASE}/books/1"))

# 4) Açarsız POST -> 401 (təhlükəsizlik nümunəsi)
show("POST /books (açarsız, 401 gözlənilir)", requests.post(f"{BASE}/books", json={"title": "X"}))

# 5) Yeni kitab əlavə et (POST)
new = {"title": "Sehrli dağ", "author": "Thomas Mann", "genre": "Roman", "year": 1924, "pages": 720}
r = requests.post(f"{BASE}/books", json=new, headers=HEADERS)
show("POST /books", r)
new_id = r.json()["id"]

# 6) Yenilə (PUT)
show("PUT /books/<id>", requests.put(f"{BASE}/books/{new_id}", json={"pages": 730}, headers=HEADERS))

# 7) Sil (DELETE)
show("DELETE /books/<id>", requests.delete(f"{BASE}/books/{new_id}", headers=HEADERS))

# 8) Olmayan kitab -> 404
show("GET /books/999 (xəta nümunəsi)", requests.get(f"{BASE}/books/999"))

# 9) Open Library-dən əlavə məlumat (xarici API, internet lazımdır)
show("GET /books/4/info", requests.get(f"{BASE}/books/4/info"))
