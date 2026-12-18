# Kitablar API-si (Flask + SQLite)

Python (Flask) ilə yazılmış öz REST API-miz. Kitablar SQLite verilənlər bazasında saxlanır (`books.db` faylı ilk işə salanda avtomatik yaranır). Dəyişdirən əməliyyatlar API açarı ilə qorunur. Brauzerdə `/docs` səhifəsində sənədlər var. Əlavə məlumat açıq Open Library API-sindən (açar tələb etmir) gəlir.

## Quraşdırma və işə salma

```bash
pip install -r requirements.txt
python app.py            # 1-ci terminal: API http://127.0.0.1:5000 ünvanında işləyir
python client.py         # 2-ci terminal: endpoint-ləri çağırıb məlumatı çıxarır
python test_api.py       # avtomatik testlər (server lazım deyil)
```

Sənədlər brauzerdə: http://127.0.0.1:5000/docs

## API açarı
POST, PUT, DELETE üçün başlıq lazımdır: `X-API-Key: kitab123`

## Endpoint-lər

| Metod  | Ünvan             | Təsvir                                              | Açar |
|--------|-------------------|-----------------------------------------------------|------|
| GET    | /                 | API haqqında məlumat                                | -    |
| GET    | /docs             | Sənədləşdirmə səhifəsi                              | -    |
| GET    | /books            | Bütün kitablar (`?genre=`, `?author=`, `?search=`)  | -    |
| GET    | /books/<id>       | Bir kitab                                           | -    |
| POST   | /books            | Yeni kitab əlavə et (JSON)                          | bəli |
| PUT    | /books/<id>       | Kitabı yenilə (JSON)                                | bəli |
| DELETE | /books/<id>       | Kitabı sil                                          | bəli |
| GET    | /books/<id>/info  | Open Library-dən əlavə məlumat                      | -    |

## Postman ilə
- GET: `http://127.0.0.1:5000/books`
- POST: `http://127.0.0.1:5000/books` → Headers: `X-API-Key = kitab123`, Body → raw → JSON:
  `{"title":"Sehrli dağ","author":"Thomas Mann","genre":"Roman","year":1924,"pages":720}`

## Status kodları
200 OK · 201 Created · 400 səhv sorğu · 401 açar səhvdir · 404 tapılmadı · 502 xarici API xətası
