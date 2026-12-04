"""v5 에셋 정리 — 누끼 매트 재구성(프린지 제거) + 2x 업스케일.

원본: assets/full/*.webp (RGBA, 높이 640)
출력: assets/full/v5/*.webp (RGBA, 높이 1280)

방식:
  1) 알파에서 실루엣 마스크를 만들고 구멍/잡섬 정리
  2) 마스크를 2px 침식한 core 만 '진짜' 픽셀로 인정
  3) 가장자리 밴드는 core 색을 바깥으로 번지게 하고, 알파는 거리 기반 램프로 재구성
     → 원본 배경색이 섞인 테두리(색 번짐·잡색)가 남지 않는다
"""
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

SRC = {"bro": "bro", "secon": "secon", "instinct": "instinct", "muse": "muse",
       "ceo": "ceo", "c1": "c1", "c2": "c2", "c3": "c3"}
OUT = "assets/full/v5"


def clean(path, out_path, height=1280):
    im = Image.open(path).convert("RGBA")
    a = np.array(im).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3]

    mask = alpha > 128
    mask = ndimage.binary_closing(mask, structure=np.ones((3, 3)), iterations=1)
    mask = ndimage.binary_fill_holes(mask)
    lab, n = ndimage.label(mask)
    if n > 1:
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes > (0.004 * mask.sum())
        mask = keep[lab]

    core = ndimage.binary_erosion(mask, structure=np.ones((3, 3)), iterations=1)
    # core 안쪽 잡색 제거
    med = np.stack([ndimage.median_filter(rgb[..., c], size=3) for c in range(3)], -1)
    noisy = (np.abs(rgb - med).max(-1) > 22)
    rgb = np.where(noisy[..., None], med, 0.6 * rgb + 0.4 * med)

    # core 바깥 밴드: 가장 가까운 core 색으로 채우고 알파를 거리 램프로
    dist, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    near = rgb[iy, ix]
    band = mask & ~core
    rgb = np.where(band[..., None], near, rgb)
    ramp = np.clip(1.15 - dist / 1.9, 0, 1)
    new_alpha = np.where(core, 255.0, ramp * 255.0)
    new_alpha = np.where(mask, new_alpha, 0.0)
    # core 가장자리 살짝 페더
    soft = ndimage.gaussian_filter(new_alpha, 0.6)
    new_alpha = np.maximum(new_alpha, np.where(core, soft, 0))

    out = np.dstack([np.clip(rgb, 0, 255), np.clip(new_alpha, 0, 255)]).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    w = round(img.width * height / img.height)
    img = img.resize((w, height), Image.LANCZOS)
    img.save(out_path, "WEBP", quality=90, method=6)
    print(out_path, img.size)


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    for k, v in SRC.items():
        clean(f"assets/full/{v}.webp", f"{OUT}/{k}.webp")
