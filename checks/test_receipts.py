"""Check the real public handler, revision replay, corruption and explicit trust boundary."""
from copy import deepcopy
from hashlib import sha256
from http.server import ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from examples.buying.model import template
from examples.buying.snapshots import Store, decode, encode, verify
from examples.reviewer_exercise import Handler

SIGNED = importlib.util.find_spec("cryptography") is not None


class ReceiptChecks(unittest.TestCase):
    def test_dont_save_if_exports_cannot_reopen(self):
        c = template()
        c["peers"] = [dict(c["peers"][0], seller="漢" * 160, venue="字" * 160,
                           listing_id="號" * 150 + str(i), variant="品" * 160) for i in range(100)]
        with self.assertRaisesRegex(ValueError, "reopen"):
            Store().review(c)

    @unittest.skipUnless(SIGNED, "signed store needs cryptography >= 40")
    def test_disallow_creating_a_signer_inside_the_product(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            Store(Path(__file__).parent / "bad-store")

    def test_repeated_review_exact_and_historical(self):
        s = Store()
        c = template()
        old = s.review(c)
        expected = encode(old)
        self.assertEqual(encode(s.review(c)), expected)
        c["offers"]["A"]["inspection"]["repair"] = 612345
        new = s.review(c)
        self.assertNotEqual(old["revision"], new["revision"])
        self.assertIsNone(old["proof"])
        self.assertEqual(encode(s.read(old["revision"])), expected)
        self.assertEqual(encode(s.open_receipt(expected)), expected)

    def test_untrusted_unsigned_result_is_not_a_source(self):
        s = Store()
        doc = s.review(template())
        doc["payload"]["result"]["answer"]["purchase_authorized"] = True
        doc["revision"] = sha256(encode(doc["payload"])).hexdigest()
        with self.assertRaisesRegex(ValueError, "replay"):
            s.open_receipt(encode(doc))

    @unittest.skipUnless(SIGNED, "signed store needs cryptography >= 40")
    def test_wrong_store_tamper_or_missing_key_cannot_authenticate(self):
        with tempfile.TemporaryDirectory() as path, tempfile.TemporaryDirectory() as other:
            s, foreign = Store(path), Store(other)
            doc = s.review(template())
            rev = doc["revision"]
            self.assertEqual(verify(doc, s.public), rev)
            self.assertEqual(Store(path).read(rev), doc)
            with self.assertRaises(ValueError):
                verify(doc, foreign.public)
            with self.assertRaises(ValueError):
                verify(doc)
            for change in ("key_id", "signature"):
                bad = deepcopy(doc)
                bad["proof"][change] = "00"
                with self.assertRaises(ValueError):
                    s.open_receipt(encode(bad))
            file = Path(path) / (rev + ".json")
            file.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                s.read(rev)
            with self.assertRaises(ValueError):
                s.review(template())
            self.assertEqual(file.read_bytes(), b"{}")
            (Path(path) / "signer.key").unlink()
            with self.assertRaises(ValueError):
                Store(path)
            self.assertFalse((Path(path) / "signer.key").exists())


class HTTPChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server.review_store = Store()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/compare/"
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, path, data=None, **headers):
        req = Request(self.url + path, data, headers={"Content-Type": "application/json", **headers})
        return urlopen(req, timeout=5)

    def test_http_review_download_change_and_resubmit(self):
        c = template()
        with self.request("evaluate", encode(c)) as r:
            doc = decode(r.read())
        rev = verify(doc)
        with self.request(f"receipt/{rev}.json") as r:
            self.assertIn("attachment", r.headers["Content-Disposition"])
            self.assertEqual(r.read(), encode(doc))
        with self.request(f"inputs/{rev}.json") as r:
            inputs = json.load(r)
        self.assertEqual(inputs, c)
        inputs["offers"]["A"]["inspection"]["repair"] = 505000
        with self.request("open", encode(inputs)) as r:
            changed = decode(r.read())
        self.assertEqual(changed["payload"]["result"]["answer"]["selected"], ["B"])
        with self.request(f"snapshot/{rev}.json") as r:
            self.assertEqual(r.read(), encode(doc))

    def test_unknown_or_malformed_receipts_do_not_fall_back_to_latest(self):
        for path in ("snapshot/" + "0" * 64 + ".json", "receipt/old.json", "inputs/sample.json"):
            with self.assertRaises(HTTPError) as err:
                self.request(path)
            self.assertEqual(err.exception.code, 404)

    def test_bad_shape_duplicate_keys_float_and_forged_authority(self):
        c = template()
        bad = [b'{}', b"[]", b"1", b"null", b'{"a":NaN}', b'{"a":1.0}', b"[" * 1500,
               b'{"schema":"buyer-lab/1",' + encode(c)[1:], encode(dict(c, evidence="VERIFIED")),
               encode(dict(c, approval=True)), b'1' * 200000]
        for data in bad:
            with self.subTest(size=len(data)), self.assertRaises(HTTPError) as err:
                self.request("evaluate", data)
            self.assertEqual(err.exception.code, 400)

    def test_only_loopback_origin(self):
        with self.assertRaises(HTTPError) as err:
            self.request("evaluate", encode(template()), Origin="https://external.invalid")
        self.assertEqual(err.exception.code, 403)
