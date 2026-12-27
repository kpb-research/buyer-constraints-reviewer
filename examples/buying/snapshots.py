"""Bind the reviewed inputs and outputs. A local signature never verifies a seller."""
from collections import OrderedDict
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
import argparse
import json
import os
import re

from .decisions import evaluate
from .model import MAX_BYTES, normalize

FORMAT = "buyer-receipt/1"
DIGEST = re.compile("[0-9a-f]{64}")


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def editable(case):
    return (json.dumps(case, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated field in JSON.")
    return obj


def _invalid_number(token):
    raise ValueError("Use whole numbers and null for missing observations.")


def decode(data):
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                          parse_float=_invalid_number, parse_constant=_invalid_number)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError("Expected a UTF-8 JSON object.") from exc


def _engine():
    """Bind executable inputs rather than a working-directory name or branch tip."""
    root = Path(__file__).resolve().parents[2]
    files = ("examples/buying/model.py", "examples/buying/evidence.py",
             "examples/buying/decisions.py", "examples/buying/snapshots.py",
             "examples/reviewer_exercise.py", "rd1/order_cost.py", "rd1/comparison.py",
             "rd1/ram.py", "rd1/amounts.py", "rd1/typed.py", "rd1/utterance.py")
    return sha256(encode({f: sha256((root / f).read_bytes()).hexdigest() for f in files})).hexdigest()


ENGINE = _engine()


def _signed_bytes(revision):
    return (FORMAT + " " + revision).encode("ascii")


def verify(doc, public_key=None):
    """Require a caller-pinned key for signed files, never a key supplied in the file."""
    if not isinstance(doc, dict) or set(doc) != {"format", "payload", "revision", "proof"} or doc["format"] != FORMAT:
        raise ValueError("Expected a buyer receipt.")
    payload, proof = doc["payload"], doc["proof"]
    if not isinstance(payload, dict) or set(payload) != {"case", "engine", "result"}:
        raise ValueError("Invalid receipt payload.")
    digest = sha256(encode(payload)).hexdigest()
    if doc["revision"] != digest:
        raise ValueError("Receipt content does not match its revision.")
    if public_key is None:
        if proof is not None:
            raise ValueError("Use the original signing store or verify with its trusted public key.")
    else:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        if not isinstance(proof, dict) or set(proof) != {"key_id", "signature"} or proof["key_id"] != sha256(public_key).hexdigest():
            raise ValueError("This receipt is not signed by the selected store.")
        try:
            key = Ed25519PublicKey.from_public_bytes(public_key)
            key.verify(bytes.fromhex(proof["signature"]), _signed_bytes(digest))
        except (InvalidSignature, TypeError, ValueError) as exc:
            raise ValueError("Invalid local receipt signature.") from exc
    if payload["engine"] != ENGINE:
        raise ValueError("Use the recorded edition to review this receipt.")
    if encode(evaluate(payload["case"])) != encode(payload["result"]):
        raise ValueError("The stored result does not replay.")
    return digest


def _store_key(root):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    if root.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError("Choose a private review directory outside the source tree.")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or root.stat().st_mode & 0o077:
        raise ValueError("Use a dedicated private review directory (mode 0700).")
    private, public = root / "signer.key", root / "verify.pub"
    if not any(root.iterdir()):
        key = Ed25519PrivateKey.generate()
        with os.fdopen(os.open(private, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(key.private_bytes_raw())
        with public.open("xb") as f:
            f.write(key.public_key().public_bytes_raw())
    if (not private.is_file() or not public.is_file() or private.is_symlink() or public.is_symlink()
            or private.stat().st_mode & 0o077):
        raise ValueError("Missing or unsafe review keys. Restore the original store.")
    key = Ed25519PrivateKey.from_private_bytes(private.read_bytes())
    if public.read_bytes() != key.public_key().public_bytes_raw():
        raise ValueError("Signing identity changed. Restore the original store.")
    return key


class Store:
    """Single local writer. Disk snapshots are immutable by name and verified on read."""
    def __init__(self, directory=None):
        self.root = Path(directory) if directory else None
        self._key = _store_key(self.root) if self.root else None
        self.public = self._key.public_key().public_bytes_raw() if self._key else None
        self._memory = OrderedDict()
        self._lock = Lock()

    def review(self, raw):
        case = normalize(raw)
        payload = dict(case=case, result=evaluate(case), engine=ENGINE)
        rev = sha256(encode(payload)).hexdigest()
        proof = None
        if self._key:
            proof = dict(key_id=sha256(self.public).hexdigest(),
                         signature=self._key.sign(_signed_bytes(rev)).hex())
        doc = dict(format=FORMAT, revision=rev, payload=payload, proof=proof)
        data = encode(doc)
        if max(len(data), len(editable(case))) > MAX_BYTES:
            raise ValueError("Reduce the case so both downloads can reopen within 192 KiB.")
        with self._lock:
            if self.root:
                dest = self.root / (rev + ".json")
                if not dest.exists():
                    with NamedTemporaryFile(dir=self.root) as f:
                        f.write(data)
                        f.flush()
                        os.fsync(f.fileno())
                        os.link(f.name, dest)
                if dest.is_symlink() or dest.read_bytes() != data:
                    raise ValueError("An existing revision is damaged. Restore it before continuing.")
            else:
                self._memory[rev] = data
                self._memory.move_to_end(rev)
                if len(self._memory) > 64:
                    self._memory.popitem(last=False)
        return doc

    def read(self, rev):
        if not DIGEST.fullmatch(rev):
            raise ValueError("Invalid revision.")
        with self._lock:
            if self.root:
                path = self.root / (rev + ".json")
                if path.is_symlink() or not path.is_file():
                    raise KeyError(rev)
                data = path.read_bytes()
            else:
                data = self._memory[rev]
        doc = decode(data)
        if verify(doc, self.public) != rev or encode(doc) != data:
            raise ValueError("Stored revision does not match the requested file.")
        return doc

    def open_receipt(self, data):
        doc = decode(data)
        rev = verify(doc, self.public)
        if self.root:
            return self.read(rev)
        return self.review(doc["payload"]["case"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--key", type=Path, help="Trusted 32-byte public verification key")
    opts = parser.parse_args()
    print(verify(decode(opts.receipt.read_bytes()), opts.key.read_bytes() if opts.key else None))
