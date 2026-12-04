"""배경 사진에서 원거리 깃대를 지운다 (v5 — 우리 홀컵·깃대를 직접 그려 넣기 위해).

- 빨간 깃발 픽셀 + 깃대 기둥(가는 세로줄) 을 마스크로 잡고
- 왼쪽 같은 높이의 배경 텍스처를 복사해 채운 뒤 경계를 부드럽게 섞는다.
"""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

SRC = 'assets/golf_bg_v36.webp'
OUT = 'assets/golf_bg_v5.webp'

im = Image.open(SRC).convert('RGB')
a = np.array(im).astype(np.float32)
h, w, _ = a.shape

# 깃발+깃대를 감싸는 사각 영역을 통째로 마스크 (그 안엔 나무·잔디·깃대뿐)
mask = np.zeros((h, w), bool)
mask[514:626, 1318:1350] = True

# 살짝 넓혀 잔여물까지
mask = ndimage.binary_dilation(mask, np.ones((5, 5)))

# 채우기: 마스크 바로 왼쪽 텍스처를 좌우 반전해 복사 (나무 결 유지)
out = a.copy()
x0, x1 = 1318, 1349
for x in range(x0, x1 + 1):
    src_x = x0 - (x - x0) - 1        # 왼쪽으로 반사
    out[514:626, x] = a[514:626, src_x]
# 세로 이음새/가로 경계 부드럽게
band = np.zeros((h, w), bool); band[512:628, 1312:1356] = True
blur = ndimage.gaussian_filter(out, (1.1, 1.1, 0))
soft = ndimage.gaussian_filter(band.astype(np.float32), 2.2)[..., None]
out = out * (1 - soft) + blur * soft
# 마스크 안쪽은 원본 대비 밝기 보정
out[514:626, x0:x1+1] *= 1.0
# 경계 페더
soft = ndimage.gaussian_filter(mask.astype(np.float32), 3.0)[..., None]
out = out * soft + a * (1 - soft)

img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
img.save(OUT, 'WEBP', quality=92, method=6)
print('saved', OUT, img.size)

# 확인용 크롭 (전/후)
before = im.crop((1240, 470, 1420, 640)).resize((540, 510), Image.LANCZOS)
after = img.crop((1240, 470, 1420, 640)).resize((540, 510), Image.LANCZOS)
canvas = Image.new('RGB', (1090, 510), (20, 20, 20))
canvas.paste(before, (0, 0)); canvas.paste(after, (550, 0))
canvas.save('_dev/v5/flag_removed.png')
