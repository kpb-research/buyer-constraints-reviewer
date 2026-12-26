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

    def test_only_a_complete_buyer_request_authorizes_the_quote(self):
        for text in (
            "I need RAM at least 20 GB for offer B.",
            "For offer A, I need RAM at least 20 GB for B.",
            "I need RAM at least 20 GB or RAM at least 32 GB.",
            "I need RAM at least 20 GB if shipping is free.",
            "I need RAM at least 20 GB. Please disregard my last message.",
            "I need RAM at least 20 GB, according to the listing.",
            "I might want offer A to require RAM at least 20 GB.",
            "I need RAM at least 20 GB/s.",
            "I need RAM at least 20 GB of storage.",
            "I need RAM at least 20 GB?",
        ):
            with self.subTest(text=text):
                self.assertEqual(exercise(**dict(DEFAULT, text=text))["status"], "HELD")

    def test_verbatim_limit_and_direction(self):
        for text, quote, amount, expected in (
            ("I need at least 21 GB RAM.", "at least 21 GB RAM", 21, "APPLIED"),
            ("I want offer A to require RAM of at least 37 GB.", "RAM of at least 37 GB", 37, "APPLIED"),
            ("Raise the minimum RAM to 13 GB for this offer.", "minimum RAM to 13 GB", 13, "APPLIED"),
            ("“Raise the minimum RAM to 13 GB” was their suggestion.", "minimum RAM to 13 GB", 13, "HELD"),
            ("I need RAM at least 21 Gb.", "RAM at least 21 Gb", 21, "HELD"),
            ("I need RAM at most 21 GB.", "RAM at most 21 GB", 21, "HELD"),
            ("I need minimum RAM 21 GB.", "RAM 21 GB", 21, "HELD"),
            ("I need RAM at least 21 GB.", "RAM at least 21 GB", 12, "HELD"),
            ("Raise the minimum RAM to 7 GB.", "minimum RAM to 7 GB", 7, "HELD"),
            ("Set the minimum RAM to 7 GB.", "minimum RAM to 7 GB", 7, "APPLIED"),
        ):
            with self.subTest(text=text):
                result = exercise(**dict(DEFAULT, text=text, quote=quote, value=amount))
                self.assertEqual(result["status"], expected)
                self.assertEqual([o["minimum_ram_gb_after"] for o in result["offers"]],
                                 [amount if expected == "APPLIED" else 8, 8])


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

    def test_whole_instruction_over_http(self):
        for pair, text, amount, after in (
            ("AA", "For offer B only, I need RAM at least 20 GB.", 20, (8, 8)),
            ("BB", "I require RAM at least 27 GB. Correction: ignore that requirement.", 27, (8, 8)),
            ("AA", "Only B needs RAM at least 22 GB", 22, (8, 8)),
            ("AA", "I need RAM at least 22 GB. Cancel that.", 22, (8, 8)),
            ("AA", "I need RAM at least 22 GB", 22, (22, 8)),
            ("BB", "For offer B only, I need RAM at least 25 GB.", 25, (8, 25)),
            ("BA", "For offer B only, I need RAM at least 25 GB.", 25, (8, 8)),
            ("BB", "Seller says RAM at least 25 GB.", 25, (8, 8)),
            ("BB", "I require RAM at least 19 GB for offer B.", 19, (8, 19)),
        ):
            with self.subTest(text=text, pair=pair):
                proposal = dict(offer=pair[0], target=pair[1], text=text, value=amount,
                                predicate="gte", quote=f"RAM at least {amount} GB")
                request = Request(self.url + "/evaluate", json.dumps(proposal).encode(),
                                  headers={"Content-Type": "application/json"})
                with urlopen(request, timeout=2) as response:
                    result = json.load(response)
                self.assertEqual(result["status"], "HELD" if after == (8, 8) else "APPLIED")
                self.assertEqual(result["offers"], [
                    dict(offer=key, reported_ram_gb=gb, minimum_ram_gb_before=8,
                         minimum_ram_gb_after=limit, eligible_before=True, eligible_after=gb >= limit)
                    for key, gb, limit in zip("AB", (12, 24), after)
                ])

    def test_invalid_shape_rejected(self):
        req = Request(self.url + "/evaluate", b"{}", headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as err:
            urlopen(req, timeout=2)
        self.assertEqual(err.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
