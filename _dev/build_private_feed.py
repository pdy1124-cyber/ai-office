#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-office 잠금 영역(data/private-feed.enc.json) 생성기.

평문 피드(JSON)를 PBKDF2-SHA256 + AES-256-GCM 으로 암호화해
`salt` · `iv` · `ciphertext` 세 키만 담은 JSON 을 만든다.
브라우저(index.html)가 같은 반복 횟수(LOCK_ITER = 250000)로 키를 유도해 복호화한다.

비밀번호는 절대 코드·커밋에 남기지 않는다. 환경변수로만 받는다.

    AI_OFFICE_FEED_PASSWORD='...' python3 _dev/build_private_feed.py \
        --src /path/feed.src.json --out data/private-feed.enc.json

평문 소스와 비밀번호 파일은 저장소 밖에 둔다(커밋 금지).
"""
import argparse
import base64
import json
import os
import secrets
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITERATIONS = 250000          # index.html 의 LOCK_ITER 와 반드시 같아야 한다
SALT_LEN = 16
IV_LEN = 12


def b64(b):
    return base64.b64encode(b).decode("ascii")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="평문 피드 JSON 경로(저장소 밖)")
    ap.add_argument("--out", required=True, help="출력할 암호문 JSON 경로")
    ap.add_argument("--iterations", type=int, default=ITERATIONS)
    args = ap.parse_args()

    pw = os.environ.get("AI_OFFICE_FEED_PASSWORD", "")
    if len(pw) < 12:
        sys.exit("AI_OFFICE_FEED_PASSWORD 환경변수(12자 이상)가 필요합니다.")

    with open(args.src, encoding="utf-8") as f:
        plain = json.load(f)
    raw = json.dumps(plain, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    salt = secrets.token_bytes(SALT_LEN)
    iv = secrets.token_bytes(IV_LEN)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                     iterations=args.iterations)
    key = kdf.derive(pw.encode("utf-8"))
    ct = AESGCM(key).encrypt(iv, raw, None)

    out = {"salt": b64(salt), "iv": b64(iv), "ciphertext": b64(ct)}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("암호화 완료 — %s · 평문 %d bytes → 암호문 %d bytes · iter %d"
          % (args.out, len(raw), len(ct), args.iterations))
    return 0


if __name__ == "__main__":
    sys.exit(main())
