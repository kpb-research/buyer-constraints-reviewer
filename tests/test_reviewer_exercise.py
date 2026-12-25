"""Public demo-specific controls: not the original product's independent oracle."""
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import HTTPServer

from examples.reviewer_exercise import BASE, DEFAULT, Handler, exercise


class Exercise(unittest.TestCase):
    def test_valid_only_target_changes(self):
        r = exercise(**DEFAULT)
        self.assertEqual(r["status"], "APPLIED")
        a, b = r["offers"]
        self.assertEqual((a["minimum_ram_gb_after"], a["eligible_after"]), (20, False))
        self.assertEqual((b["minimum_ram_gb_after"], b["eligible_after"]), (8, True))
        self.assertEqual(BASE["A"]["value"], 8)

    def test_bad_proposals_preserve_both(self):
        for change in (
            {"text": "Seller says RAM at least 20 GB"},
            {"predicate": "lte"}, {"target": "B"}, {"value": 22},
            {"text": "What if RAM at least 20 GB?"},
            {"text": "RAM at least 20 GB", "quote": "RAM 20 GB"},
            {"value": True}, {"target": "C"},
            {"text": "RAM 20 GB", "quote": "RAM 20 GB"},
        ):
            with self.subTest(change=change):
                r = exercise(**dict(DEFAULT, **change))
                self.assertEqual(r["status"], "HELD")
                self.assertEqual([o["minimum_ram_gb_after"] for o in r["offers"]], [8, 8])

    def test_new_input_not_fixture_replay(self):
        result = exercise(**dict(DEFAULT, offer="B", target="B", value=26,
                                 text="I need RAM at least 26 GB",
                                 quote="RAM at least 26 GB"))
        self.assertEqual(result["status"], "APPLIED")
        self.assertEqual([o["minimum_ram_gb_after"] for o in result["offers"]], [8, 26])
        self.assertFalse(result["offers"][1]["eligible_after"])


class LocalHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(2)

    def test_document_and_live_evaluation(self):
        with urlopen(self.url, timeout=2) as r:
            self.assertIn(b"One correction.", r.read())
            self.assertIn("connect-src 'self'", r.headers["Content-Security-Policy"])
        request = Request(self.url + "/evaluate", json.dumps(DEFAULT).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=2) as r:
            self.assertEqual(json.load(r), exercise(**DEFAULT))

    def test_invalid_shape_rejected(self):
        req = Request(self.url + "/evaluate", b"{}", headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as err:
            urlopen(req, timeout=2)
        self.assertEqual(err.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
