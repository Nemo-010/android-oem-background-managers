"""Tiny JSON-backed request cache so re-runs never re-hit the origin."""
import json, os, hashlib, threading
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache')
os.makedirs(ROOT, exist_ok=True)
_lock = threading.Lock()

def _key(path):
    return hashlib.sha1((path).encode()).hexdigest() + '.json'

def get(path):
    f = os.path.join(ROOT, _key(path))
    if os.path.exists(f):
        with open(f) as fh:
            return json.load(fh)
    return None

def put(path, status, body, length=None):
    with _lock:
        with open(os.path.join(ROOT, _key(path)), 'w') as fh:
            json.dump({'path': path, 'status': status, 'length': length, 'body': body}, fh)
