#!/usr/bin/env python3
# usage: export_cookies.py <앱이름: Dia, Arc 등> <out_cookies.txt>
# gallery-dl이 직접 못 읽는 Chromium 계열 브라우저(Mac)에서 instagram.com 쿠키만 꺼내 cookies.txt로 저장.
# 처음 실행 시 키체인 접근 허용 창이 뜨면 "허용".
import sqlite3, subprocess, sys, hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

import os, shutil, tempfile
app, out = sys.argv[1], sys.argv[2]
src = os.path.expanduser(f"~/Library/Application Support/{app}/User Data/Default/Cookies")
db = os.path.join(tempfile.mkdtemp(), "c.db"); shutil.copy(src, db)  # 브라우저가 잠가 둬서 복사본 사용
pw = subprocess.check_output(["security", "find-generic-password", "-w", "-s", f"{app} Safe Storage"]).strip()
key = PBKDF2HMAC(algorithm=hashes.SHA1(), length=16, salt=b"saltysalt", iterations=1003).derive(pw)

def dec(host, v):
    if v[:3] != b"v10":
        return v.decode()
    d = Cipher(algorithms.AES(key), modes.CBC(b" " * 16)).decryptor()
    p = d.update(v[3:]) + d.finalize()
    p = p[: -p[-1]]
    if p[:32] == hashlib.sha256(host.encode()).digest():
        p = p[32:]
    return p.decode()

rows = sqlite3.connect(db).execute(
    "select host_key,path,is_secure,expires_utc,name,value,encrypted_value from cookies where host_key like '%instagram.com'")
with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:  # 처음부터 본인만 읽기
    f.write("# Netscape HTTP Cookie File\n")
    for host, path, sec, exp, name, val, enc in rows:
        v = val or dec(host, enc)
        e = max(0, int(exp / 1e6 - 11644473600)) if exp else 0
        f.write(f"{host}\t{'TRUE' if host.startswith('.') else 'FALSE'}\t{path}\t{'TRUE' if sec else 'FALSE'}\t{e}\t{name}\t{v}\n")
print("saved", out)
