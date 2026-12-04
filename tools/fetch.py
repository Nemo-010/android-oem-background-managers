"""Small, stall-aware HTTP client for dumps.tadiphone.dev (cgit over nginx).

The origin stops sending after roughly 16-24 KB of a single response; that is a
property of the host, not of the client (measured: unchanged with a 8 MB receive
buffer, a browser User-Agent, HTTP/1.0, TLS 1.2, and through two independent
CORS proxies). Directory pages below that size arrive complete, so every fetch
stops as soon as it can tell it has everything: `</html>` for HTML, or the
declared Content-Length for a file.
"""
import socket, ssl, time, re, gzip, threading

HOST = "dumps.tadiphone.dev"
# the host starts answering 429 when pushed; keep three requests in flight at most
_slots = threading.Semaphore(3)
_min_gap = 0.10
_next_at = [0.0]
_gap_lock = threading.Lock()


def _pace():
    with _gap_lock:
        now = time.time()
        wait = _next_at[0] - now
        if wait > 0:
            time.sleep(wait)
            now = time.time()
        _next_at[0] = now + _min_gap
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")


def _connect():
    ctx = ssl.create_default_context()
    ctx.set_alpn_protocols(["http/1.1"])
    s = socket.create_connection((HOST, 443), timeout=40)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return ctx.wrap_socket(s, server_hostname=HOST)


def _parse_head(raw):
    head = raw.split(b"\r\n\r\n", 1)[0].decode("latin-1")
    lines = head.split("\r\n")
    m = re.match(r"HTTP/\d\.\d (\d+)", lines[0] if lines else "")
    hdrs = {}
    for ln in lines[1:]:
        k, _, v = ln.partition(":")
        hdrs[k.strip().lower()] = v.strip()
    return (int(m.group(1)) if m else 0), hdrs


def fetch(path, idle=3.0, hard=60.0, tries=3, stop_at_html=True):
    """Return dict(status, headers, body(bytes), complete(bool), elapsed)."""
    last = None
    for attempt in range(tries):
        try:
            return _fetch(path, idle, hard, stop_at_html)
        except (OSError, TimeoutError) as e:
            last = e
            time.sleep(1 + 2 * attempt)
    raise last


def _fetch(path, idle, hard, stop_at_html):
    _slots.acquire()
    try:
        return _fetch_inner(path, idle, hard, stop_at_html)
    finally:
        _slots.release()


def _fetch_inner(path, idle, hard, stop_at_html):
    _pace()
    ss = _connect()
    req = (f"GET {path} HTTP/1.1\r\nHost: {HOST}\r\nUser-Agent: {UA}\r\n"
           f"Accept: */*\r\nConnection: close\r\n\r\n")
    ss.sendall(req.encode())
    start = time.time()
    buf = b""
    ss.settimeout(idle)
    deadline = start + hard
    complete = False
    while time.time() < deadline:
        try:
            chunk = ss.recv(65536)
        except socket.timeout:
            break
        except OSError:
            break
        if not chunk:
            complete = True
            break
        buf += chunk
        head, _, body = buf.partition(b"\r\n\r\n")
        if not _:
            continue
        if b"content-length:" in head.lower():
            m = re.search(rb"content-length:\s*(\d+)", head, re.I)
            if m and len(body) >= int(m.group(1)):
                complete = True
                break
        elif stop_at_html and b"</html>" in body:
            complete = True
            break
    try:
        ss.close()
    except OSError:
        pass
    status, hdrs = _parse_head(buf)
    body = buf.partition(b"\r\n\r\n")[2]
    if hdrs.get("content-encoding") == "gzip" and body:
        try:
            body = gzip.decompress(body)
        except OSError:
            pass
    return {"status": status, "headers": hdrs, "body": body,
            "complete": complete, "elapsed": round(time.time() - start, 2)}


def get_text(path, **kw):
    r = fetch(path, **kw)
    return r["status"], r["body"].decode("utf-8", "replace"), r


def headers_only(path, hard=15.0, tries=2):
    """Read the status line and headers, drop the body: size without download."""
    last = None
    for attempt in range(tries):
        try:
            return _headers_only(path, hard)
        except (OSError, TimeoutError) as e:
            last = e
            time.sleep(1 + attempt)
    return {"status": 0, "headers": {}, "length": None, "err": str(last)}


def _headers_only(path, hard):
    _slots.acquire()
    try:
        return _headers_only_inner(path, hard)
    finally:
        _slots.release()


def _headers_only_inner(path, hard):
    _pace()
    ss = _connect()
    req = (f"GET {path} HTTP/1.1\r\nHost: {HOST}\r\nUser-Agent: {UA}\r\n"
           f"Accept: */*\r\nConnection: close\r\n\r\n")
    ss.sendall(req.encode())
    buf = b""
    start = time.time()
    ss.settimeout(hard)
    try:
        while b"\r\n\r\n" not in buf and time.time() - start < hard:
            chunk = ss.recv(2048)
            if not chunk:
                break
            buf += chunk
    except (socket.timeout, OSError):
        pass
    finally:
        try:
            ss.close()
        except OSError:
            pass
    if not buf:
        raise TimeoutError("no response")
    status, hdrs = _parse_head(buf)
    cl = hdrs.get("content-length")
    return {"status": status, "headers": hdrs,
            "length": int(cl) if cl and cl.isdigit() else None}
