import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


QUOTE = dict(grams=100, minutes=120, kg_cents=11000, hour_cents=450, markup=60)
JOB = dict(**QUOTE, name="Teste", filament="PLA", model=0)


class ApiTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "db.sqlite"
        self.client = TestClient(create_app(self.path, False))
        self.addCleanup(self.client.close)

    def add(self):
        response = self.client.post("/api/jobs", json=JOB)
        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    def change(self, key, action):
        return self.client.patch(f"/api/jobs/{key}", json={"action": action}).status_code

    def test_quote(self):
        result = self.client.post("/api/quote", json=QUOTE)
        self.assertEqual(result.json(), dict(material=1100, machine=900, cost=2000, price=3200))

    def test_rounding(self):
        data = dict(grams=1, minutes=1, kg_cents=500, hour_cents=30, markup=25)
        self.assertEqual(self.client.post("/api/quote", json=data).json()["price"], 3)

    def test_invalid_input(self):
        for patch in ({"name": "  "}, {"grams": -1}, {"markup": 501}, {"price": 0},
                      {"minutes": 1.5}, {"model": 5}, {"filament": "unknown"}):
            with self.subTest(patch=patch):
                self.assertEqual(self.client.post("/api/jobs", json=JOB | patch).status_code, 422)

    def test_invalid_transitions(self):
        self.assertEqual(self.change(42, "start"), 404)
        key = self.add()
        self.assertEqual(self.change(key, "finish"), 409)
        self.assertEqual(self.change(key, "cancel"), 204)
        self.assertEqual(self.change(key, "start"), 409)

    def test_concurrent_start(self):
        keys = [self.add(), self.add()]
        with ThreadPoolExecutor(max_workers=2) as pool:
            codes = list(pool.map(lambda key: self.change(key, "start"), keys))
        self.assertCountEqual(codes, [204, 409])
        self.assertEqual(self.change(keys[codes.index(204)], "finish"), 204)
        self.assertEqual(self.change(keys[codes.index(409)], "start"), 204)

    def test_persistence(self):
        self.add()
        with TestClient(create_app(self.path, True)) as reopened:
            jobs = reopened.get("/api/jobs").json()["jobs"]
            self.assertEqual([j["name"] for j in jobs], ["Teste"])
