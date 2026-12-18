"""
Avtomatik testlər. Server açmaq lazım deyil.
İşə salmaq:  python test_api.py
"""
import os
import tempfile
import unittest

import app as app_module

HEADERS = {"X-API-Key": "kitab123"}


class BooksApiTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        app_module.app.config["DATABASE"] = self.path
        app_module.init_db()
        self.client = app_module.app.test_client()

    def tearDown(self):
        os.remove(self.path)

    def test_list_books(self):
        r = self.client.get("/books")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["count"], 6)

    def test_filter_by_genre(self):
        r = self.client.get("/books?genre=Roman")
        self.assertEqual(r.get_json()["count"], 2)

    def test_get_one_and_404(self):
        self.assertEqual(self.client.get("/books/1").status_code, 200)
        self.assertEqual(self.client.get("/books/999").status_code, 404)

    def test_post_requires_key(self):
        r = self.client.post("/books", json={"title": "A", "author": "B", "genre": "C"})
        self.assertEqual(r.status_code, 401)

    def test_post_validation(self):
        r = self.client.post("/books", json={"title": "A"}, headers=HEADERS)
        self.assertEqual(r.status_code, 400)

    def test_create_update_delete(self):
        r = self.client.post("/books", json={"title": "A", "author": "B", "genre": "C"}, headers=HEADERS)
        self.assertEqual(r.status_code, 201)
        book_id = r.get_json()["id"]
        r = self.client.put(f"/books/{book_id}", json={"pages": 100}, headers=HEADERS)
        self.assertEqual(r.get_json()["pages"], 100)
        r = self.client.delete(f"/books/{book_id}", headers=HEADERS)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(f"/books/{book_id}").status_code, 404)

    def test_docs_page(self):
        r = self.client.get("/docs")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Kitablar API", r.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
