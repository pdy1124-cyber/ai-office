#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-office 잠금 피드에 VIP 키를 봉인한다 (v7.2.2 보관함용).

`data/private-feed.enc.json` 을 **팀 비밀번호**로 복호화 → `vipKeys[]` 추가 →
같은 비밀번호로 **새 salt·iv** 로 다시 암호화한다. 다른 필드(feed·ops·pinned·updated)는
그대로 보존한다.

원칙
  · 비밀번호는 절대 코드·커밋·화면에 남기지 않는다 — 환경변수로만 받는다.
  · 평문 키는 저장소 밖에서 **표준입력**으로만 받는다(파일·인자로 넘기지 말 것).
  · 출력에는 건수만 찍고 키 값은 찍지 않는다.

사용(저장소 루트에서)
    AI_OFFICE_FEED_PASSWORD='...' python3 _dev/seal_vip_keys.py \
        --feed data/private-feed.enc.json --dry-run        # 미리보기(파일 안 씀)
    AI_OFFICE_FEED_PASSWORD='...' python3 _dev/seal_vip_keys.py \
        --feed data/private-feed.enc.json <<'EOF'
    대표님 마스터|SSVIP-....
    지인 초대 A|SSVIP-....
    EOF

표준입력 한 줄 = `라벨|키` (라벨 생략 시 `vip-01`…). 앞뒤 공백은 지운다.
"""
import argparse
import base64
import io
import json
import os
import secrets
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITERATIONS = 250000          # index.html 의 LOCK_ITER 와 반드시 같다
SALT_LEN, IV_LEN = 16, 12


def b64(b):
    return base64.b64encode(b).decode("ascii")


def key_from(pw, salt):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                      iterations=ITERATIONS).derive(pw.encode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed", default="data/private-feed.enc.json")
    ap.add_argument("--dry-run", action="store_true", help="복호화·병합만 하고 파일은 쓰지 않음")
    args = ap.parse_args()

    pw = os.environ.get("AI_OFFICE_FEED_PASSWORD", "")
    if len(pw) < 12:
        sys.exit("AI_OFFICE_FEED_PASSWORD 환경변수(12자 이상)가 필요합니다.")

    with io.open(args.feed, encoding="utf-8") as f:
        box = json.load(f)
    try:
        raw = AESGCM(key_from(pw, base64.b64decode(box["salt"]))).decrypt(
            base64.b64decode(box["iv"]), base64.b64decode(box["ciphertext"]), None)
    except Exception as e:
        sys.exit("복호화 실패 — 비밀번호가 이 암호문과 맞지 않거나 파일이 손상됐습니다(%s). 파일은 그대로입니다."
                 % type(e).__name__)
    plain = json.loads(raw.decode("utf-8"))

    keys = []
    for line in sys.stdin.read().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "|" in line:
            label, key = line.split("|", 1)
        else:
            label, key = "", line
        key = key.strip()
        if len(key) < 6 or len(key) > 64:
            sys.exit("키 길이가 이상합니다(6~64자) — 입력 %d번째 줄" % (len(keys) + 1))
        keys.append({"label": (label.strip() or ("vip-%02d" % (len(keys) + 1)))[:40], "key": key})
    if not keys:
        sys.exit("표준입력으로 키를 받지 못했습니다(한 줄에 하나, `라벨|키`).")
    if len(keys) > 24:
        sys.exit("키가 너무 많습니다(최대 24개).")

    plain["vipKeys"] = keys
    out_raw = json.dumps(plain, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    salt, iv = secrets.token_bytes(SALT_LEN), secrets.token_bytes(IV_LEN)
    ct = AESGCM(key_from(pw, salt)).encrypt(iv, out_raw, None)

    # 왕복 확인 — 새 암호문을 다시 풀어 vipKeys 가 그대로인지
    back = json.loads(AESGCM(key_from(pw, salt)).decrypt(iv, ct, None).decode("utf-8"))
    if len(back.get("vipKeys", [])) != len(keys) or back.get("feed") != plain.get("feed"):
        sys.exit("왕복 확인 실패 — 파일을 쓰지 않았습니다.")

    if not args.dry_run:
        tmp = args.feed + ".tmp"
        with io.open(tmp, "w", encoding="utf-8") as f:
            json.dump({"salt": b64(salt), "iv": b64(iv), "ciphertext": b64(ct)}, f,
                      ensure_ascii=False, indent=1)
            f.write("\n")
        os.replace(tmp, args.feed)

    print("%s — vipKeys %d건 · 피드 %d건 유지 · 암호문 %d bytes · iter %d"
          % ("미리보기(파일 미변경)" if args.dry_run else "봉인 완료",
             len(keys), len(plain.get("feed", [])), len(ct), ITERATIONS))
    print("라벨: " + ", ".join(k["label"] for k in keys))
    return 0


if __name__ == "__main__":
    sys.exit(main())
