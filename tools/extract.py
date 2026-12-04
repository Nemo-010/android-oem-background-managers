"""Extract real files out of the dumps, one blob at a time.

The archive's front end truncates every response at roughly 24 KB, so a file is
only usable if it arrives whole. Two facts make this workable:

  * `ETag` on a `/plain/` response is the file's git blob SHA-1, so a download
    can be proved complete against the archive's own object id rather than
    trusted.
  * `git-upload-pack` accepts `want <blob-sha>`, so a single file can be fetched
    as a one-object pack without cloning the dump.

`extract()` tries the plain view first, falls back to the upload-pack route, and
returns only bytes whose SHA-1 matches. Anything truncated is reported, not
saved.
"""
import os, sys, json, re, zlib, hashlib, socket, ssl, time

HOST = "dumps.tadiphone.dev"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "files")
MANIFEST = os.path.join(HERE, "..", "files", "manifest.jsonl")


def _connect(tries=4):
    last = None
    for i in range(tries):
        try:
            ctx = ssl.create_default_context()
            ctx.set_alpn_protocols(["http/1.1"])
            s = socket.create_connection((HOST, 443), timeout=40)
            return ctx.wrap_socket(s, server_hostname=HOST)
        except (OSError, TimeoutError) as e:
            last = e
            time.sleep(2 + 3 * i)
    raise last


def _read(ss, idle=4.0, hard=40.0):
    buf, t0 = b"", time.time()
    ss.settimeout(idle)
    while time.time() - t0 < hard:
        try:
            d = ss.recv(65536)
        except socket.timeout:
            break
        if not d:
            break
        buf += d
    return buf


def plain(vendor, repo, path, ref, tries=3):
    """(declared length, etag blob sha, body) for a file's plain view."""
    last = None
    for i in range(tries):
        try:
            return _plain(vendor, repo, path, ref)
        except (OSError, TimeoutError) as e:
            last = e
            time.sleep(2 + 3 * i)
    return {"status": 0, "length": None, "blob": None, "body": b"", "err": str(last)}


def _plain(vendor, repo, path, ref):
    p = f"/dumps/{vendor}/{repo}/plain/{path}?h={ref}"
    ss = _connect()
    ss.sendall(f"GET {p} HTTP/1.1\r\nHost: {HOST}\r\nUser-Agent: curl/8\r\n"
               f"Connection: close\r\n\r\n".encode())
    buf = _read(ss)
    ss.close()
    head, _, body = buf.partition(b"\r\n\r\n")
    h = head.decode("latin-1")
    cl = re.search(r"(?i)^content-length: (\d+)", h, re.M)
    et = re.search(r'(?i)^etag: "([0-9a-f]{40})"', h, re.M)
    st = re.search(r"^HTTP/\d\.\d (\d+)", h)
    return {"status": int(st.group(1)) if st else 0,
            "length": int(cl.group(1)) if cl else None,
            "blob": et.group(1) if et else None, "body": body}


def upload_pack(vendor, repo, sha):
    """One-object pack for a blob sha, via git-upload-pack."""
    want = f"want {sha}\n".encode()
    body = ("%04x" % (len(want) + 4)).encode() + want + b"0000" + b"0009done\n"
    ss = _connect()
    ss.sendall((f"POST /dumps/{vendor}/{repo}/git-upload-pack HTTP/1.1\r\nHost: {HOST}\r\n"
                "User-Agent: git/2.54.1\r\n"
                "Content-Type: application/x-git-upload-pack-request\r\n"
                f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode() + body)
    buf = _read(ss, idle=6.0, hard=60.0)
    ss.close()
    return buf.partition(b"\r\n\r\n")[2]


def unpack(pack):
    """First object out of a pack stream, or None when it is incomplete."""
    i = pack.find(b"PACK")
    if i < 0:
        return None
    p = pack[i:]
    if len(p) < 12:
        return None
    count = int.from_bytes(p[8:12], "big")
    if count < 1:
        return None
    off, b = 12, p[12]
    typ, size, shift = (b >> 4) & 7, b & 15, 4
    off += 1
    while b & 0x80:
        b = p[off]
        off += 1
        size |= (b & 0x7f) << shift
        shift += 7
    if typ not in (1, 3):
        return None
    d = zlib.decompressobj()
    try:
        out = d.decompress(p[off:]) + d.flush()
    except zlib.error:
        return None
    if not d.eof or len(out) != size:
        return None
    return out


def blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def extract(vendor, repo, ref, path, dest_root=None):
    """Return (ok, info). Bytes are written only when they verify."""
    info = {"vendor": vendor, "repo": repo, "ref": ref, "path": path}
    r = plain(vendor, repo, path, ref)
    info.update(status=r["status"], declared=r["length"], blob=r["blob"])
    data, how = None, None
    if r["status"] == 200 and r["length"] is not None:
        if len(r["body"]) >= r["length"]:
            data, how = r["body"][:r["length"]], "plain"
        elif r["blob"]:
            packed = unpack(upload_pack(vendor, repo, r["blob"]))
            if packed is not None:
                data, how = packed, "upload-pack"
    if data is None:
        info.update(ok=False, reason=f"truncated at {len(r['body'])} of {r['length']}",
                    got=len(r["body"]))
        return False, info
    sha = blob_sha1(data)
    if r["blob"] and sha != r["blob"]:
        info.update(ok=False, reason=f"sha mismatch {sha} != {r['blob']}")
        return False, info
    root = dest_root or OUT
    dest = os.path.join(root, info.get("family", "misc"), f"{vendor}_{repo}", path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(data)
    info.update(ok=True, how=how, sha1=sha, size=len(data), saved=os.path.relpath(dest, root))
    return True, info


def log(info):
    with open(MANIFEST, "a") as fh:
        fh.write(json.dumps(info) + "\n")


if __name__ == "__main__":
    # smoke test: one small text file, one 19 KB jar
    tests = [("oplus", "op516e", "qssi-user-12-SKQ1.211019.001-1647365115418-release-keys",
              "system_ext/bin/hans"),
             ("samsung", "a15", "a15nsxx-user-15-AP3A.240905.015.A2-A155FXXS7CYG4-release-keys",
              "system/system/framework/com.sec.android.sdhmssdk.framework-v1.jar")]
    for v, rp, ref, p in tests:
        ok, info = extract(v, rp, ref, p)
        print(("OK  " if ok else "FAIL"), p, info.get("size"), info.get("how"),
              info.get("reason", ""))
