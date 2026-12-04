# ai-office v6 Google Flow 5단계 무대 프롬프트 정식 규격 (재요청용)

`index.html` 히어로 무대(`assets/videos/v6_ph1.mp4` ~ `v6_ph5.mp4`) 영상 제작을 Google Flow로 재요청할 때 사용하는 정식 프롬프트 정의서입니다.

## 1. 공통 제작 규격
- **모델 / 옵션**: Google Flow `Omni 1.2 Flash` · `Frames` (이미지→영상) · `16:9` 가로 · `720p` · `8초` · `24fps` · 무음
- **일관성 · 의상**: Nano Banana 2.1로 16:9 기준컷을 먼저 생성하고, 동일 인물·의상을 참조 이미지로 고정. **Google Flow 영상 변환 정책이 통과되는 선에서 최대한 과감한 노출의 프리미엄 골프웨어**(타이트 슬리브리스 크롭/홀터넥 탑 + 초미니 플리츠 골프 스커트 등)로 설정 (정책 거부 발생 시 통과되는 최대치까지 한 단계씩만 조절)
- **필수 검수 포인트 (2026-12-05 오빠 피드백 반영)**:
  1. **4단계(퍼팅 홀인)**: 서서 구경하거나 다른 채를 드는 오류 금지 — **양손으로 퍼터를 잡고 실제 퍼팅 스트로크 → 공이 굴러 홀컵에 들어가는 장면**이 반드시 나와야 함
  2. **5단계(보고 & 피날레)**: 멀리서 파이팅만 하고 끝나지 않고 — **마지막에 카메라(대표님 시점) 또는 대표님을 향해 밝게 웃으며 다가와 두 팔을 벌려 안아주는 장면**으로 끝나야 함

---

## 2. 단계별 정식 프롬프트

### 1️⃣ 티샷 (드라이버) — `v6_ph1.mp4`
- **재요청 지시**: 티박스에서 드라이버 티샷 후 페어웨이를 바라보고, 옆에서 태블릿으로 샷 데이터를 기록하는 장면
- **Google Flow 영문 프롬프트**:
```text
Cinematic live-action 16:9 golf course scene in warm morning sunlight. A glamorous Korean woman in a bold, form-fitting cropped sleeveless golf top and ultra-mini pleated golf skirt tees off with a driver, smooth athletic follow-through watching the ball soar down the lush green fairway. Beside the tee box, a smiling female assistant in matching bold fitted golfwear holds a tablet recording the shot data. Natural handheld camera, realistic skin texture, crisp depth of field, 8-second smooth motion.
```

### 2️⃣ 카트 이동 (페어웨이) — `v6_ph2.mp4`
- **재요청 지시**: 팀원 전원이 골프 카트에 탑승해 햇살 좋은 페어웨이 카트 도로를 따라 이동하는 장면
- **Google Flow 영문 프롬프트**:
```text
Cinematic live-action 16:9 golf course scene. A sleek golf cart carrying the team and glamorous Korean female golfers in bold, form-fitting sleeveless golf tops and ultra-mini pleated skirts cruises smoothly along a sunlit cart path beside a manicured emerald fairway. Hair gently moves in the breeze, teammates chat and point ahead toward the green. Tracking shot from a parallel angle, natural golden sunlight, realistic motion, 8-second loop-friendly clip.
```

### 3️⃣ 아이언 세컨샷 — `v6_ph3.mp4`
- **재요청 지시**: 페어웨이에서 아이언 세컨샷을 치고 뒤에서 팀원들이 박수로 응원하는 장면
- **Google Flow 영문 프롬프트**:
```text
Cinematic live-action 16:9 golf course scene on a sunny fairway. A glamorous Korean female golfer in a bold, form-fitting sleeveless golf top and ultra-mini pleated skirt takes a crisp iron approach shot, clean turf divot and smooth follow-through toward the distant green flag. Behind her, smiling teammates in matching bold golfwear watch intently and clap in encouragement. Medium-wide cinematic shot, natural sunlight, realistic physics, 8-second clip.
```

### 4️⃣ 퍼팅 홀인 (퍼터 동작 필수) — `v6_ph4.mp4`
- **재요청 지시**: 그린 위에서 **실제로 퍼터를 잡고 퍼팅 스트로크를 해서 공이 홀컵에 들어간 뒤** 팀원과 하이파이브하는 장면 (퍼터 안 하는 오류 금지)
- **Google Flow 영문 프롬프트**:
```text
Cinematic live-action 16:9 close-to-medium shot on a manicured putting green. A glamorous Korean female golfer in a bold, form-fitting cropped sleeveless golf top and ultra-mini pleated skirt bends slightly in a focused putting stance, holding a putter with both hands. She makes a smooth, controlled pendulum putting stroke, striking the white golf ball cleanly. The camera follows the ball rolling across the green and dropping straight into the hole cup. She immediately straightens up with a bright, thrilled smile and exchanges a celebratory high-five with a teammate beside the pin. Real putting stroke required, no full swing.
```

### 5️⃣ 보고 & 피날레 (마지막 안으러 오기 필수) — `v6_ph5.mp4`
- **재요청 지시**: 클럽하우스 앞에서 태블릿 보고를 마친 뒤, **마지막에 대표님(카메라) 쪽으로 환하게 웃으며 걸어와 두 팔 벌려 안아주는 피날레**
- **Google Flow 영문 프롬프트**:
```text
Cinematic live-action 16:9 golden-hour scene in front of an upscale golf clubhouse terrace. A glamorous Korean female assistant in a bold, form-fitting cropped sleeveless golf top and ultra-mini pleated skirt briefly shows positive results on a tablet with a proud smile, then lowers the tablet, looks directly toward the camera (POV of the CEO) with a radiant, affectionate smile, walks forward with open arms, and gives a warm, celebratory hug into the camera/viewer to wrap up the round. Warm sunset glow, shallow depth of field, smooth emotional 8-second finale.
```
