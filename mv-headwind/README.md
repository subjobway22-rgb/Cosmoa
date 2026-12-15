# HEADWIND SENSATION – 애프터 이펙트 뮤직비디오

첨부한 캐릭터 5명과 음악(kaazoom "Headwind Sensation", 3분 39초)으로 만든 애프터 이펙트 뮤직비디오 프로젝트입니다.
스크립트 하나를 실행하면 AE 안에서 컴프 전체(배경, 컷, 비트 연출, 타이틀, 렌더 큐)가 자동으로 만들어집니다.

## 폴더 구성

| 경로 | 내용 |
|---|---|
| `MV_HeadwindSensation.jsx` | **AE에서 실행할 스크립트** |
| `assets/song.mp3` | 음악 |
| `assets/chars/*_body.png` | 전신 이미지(투명 PNG, AI 4배 업스케일) |
| `assets/chars/*_face.png` | 클로즈업용 흉상 이미지(투명 PNG, AI 4배 업스케일) |
| `assets/src/` | 원본 이미지: 5인 합본(`lineup.jpg`), 설정화 2장(`sheet_a.webp`, `sheet_b.webp`) |
| `preview/MV_preview_1280x720.mp4` | AE 없이 Python으로 렌더링한 타이밍·구도 미리보기 |
| `tools/` | 타임라인 정의, 스크립트 생성기, 미리보기 렌더러, 캐릭터 추출 도구 |

## 캐릭터와 이미지

| 캐릭터 | 전신 | 클로즈업 |
|---|---|---|
| 01 MIYU | 5인 합본에서 추출 | 5인 합본에서 추출한 흉상 |
| 02 AZURE | 설정화 B | 설정화 A |
| 03 RURI | 설정화 B | 설정화 B |
| 04 SERA | 설정화 A | 설정화 A |
| 05 HANA | 설정화 A | 설정화 A |

- 이름과 특기는 프로필 카드를 따랐습니다. AZURE는 카드가 없어 임시 이름입니다.
- 그룹명 Lumiéra는 엔딩 타이틀 부제에 들어갑니다.
- 원화가 작아서(얼굴 폭 약 100px) 모든 조각을 애니 그림 전용 AI 업스케일러(Real-ESRGAN anime, 4배)로 키웠습니다. 그래서 클로즈업에서도 선이 뭉개지지 않고, 대부분의 컷에서는 오히려 축소해서 씁니다.
- Miyu는 배경이 투명한 설정화가 없어서 5인 합본 그림을 씁니다. 그래서 팔이 원본 그대로 잘려 있습니다.

## 사용 방법

1. 이 폴더(`mv-headwind`)를 통째로 PC에 내려받습니다. `assets` 폴더가 jsx 파일 옆에 있어야 합니다.
2. After Effects(CC 2019 이상, 한국어판·영어판 모두 가능)를 엽니다.
3. **파일 › 스크립트 › 스크립트 파일 실행…**에서 `MV_HeadwindSensation.jsx`를 선택합니다.
4. 완료 알림이 뜨면 `MV_Main` 컴프가 열리고, 렌더 큐에 추가되며, 같은 폴더에 `.aep`로 저장됩니다.
5. 렌더 큐에서 렌더링하면 `MV_HeadwindSensation.mp4`가 나옵니다. 한국어판 AE에서 H.264 템플릿이 자동으로 지정되지 않으면 출력 모듈에서 H.264를 직접 고르세요.

## 레퍼런스에서 가져온 연출

레퍼런스 영상(홀로라이브 EN Advent "Team Tomodachi" 커버 MV)을 분석해 아래 연출을 옮겨 왔습니다.

- 오프닝: 주황 듀오톤과 주사선을 깐 **눈 익스트림 클로즈업**, 이어서 빨간 **HUD 원형 링 타이틀 카드**와 STARRING 크레딧, 초상화 프레임
- **멤버 소개(프로필) 컷**: 곡 제목의 '맞바람'을 모티프로 새로 디자인했습니다.
  - 가운데에는 전신이 바람을 거슬러 미끄러져 들어오며 잔상을 남깁니다.
  - 오른쪽 사선 패널에는 같은 캐릭터의 클로즈업이 있고, 패널 테두리에 글로우를 넣었습니다.
  - 왼쪽에는 `MEMBER 0N / 05` 헤더, 이름(16분음표마다 한 글자씩, 글로우), 역할, 외곽선 번호가 들어갑니다.
  - 배경은 캐릭터 색 사선 그라데이션입니다. 바람 줄기가 오른쪽에서 왼쪽으로 지나가고, 사선 띠와 대형 외곽선 이름이 흐릅니다.
- **렌즈 플레어**: AE 기본 이펙트 Lens Flare(`FX_LensFlare` 레이어)를 씁니다. 소개 컷에서는 패널 테두리 위를 지나가고, 후렴 시작에는 크게 터지고, 엔딩 타이틀 위를 가로지릅니다. Video Copilot Optical Flares가 있으면 이 레이어의 이펙트만 바꾸면 됩니다
- **기울어진 중심 이탈 클로즈업**: 12fps 스텝 모션(애니메이션 "투스" 느낌)과 미세 흔들림
- **듀오톤 틴트**: 시안, 보라, 그린, 블루 + 주사선
- **사선 5분할 콜라주**: 패널이 위아래에서 교차로 들어옴
- **얼굴 아이콘 패턴 배경**: 대각선으로 흐름
- **글로우 단어 인서트**: HEADWIND, SENSATION
- **그룹 컷의 회전(롤)**, 후렴 컷마다 **가로 띠 글리치**, 후렴 시작에 **반전 플래시**
- 엔딩: **반짝이 채움 그룹 실루엣**, 이어서 타이틀 로고

## 구성 (85 BPM, 1마디 ≈ 2.82초)

| 구간 | 시간 | 연출 |
|---|---|---|
| INTRO | 0:00–0:08 | 눈 클로즈업(주황 톤) → HUD 타이틀 → 크레딧과 5인 초상화 |
| VERSE 1 | 0:08–0:31 | 멤버 소개 01 MIYU → 클로즈업 → 02 AZURE → 클로즈업 → 03 RURI |
| PRE-CHORUS | 0:31–0:42 | 04 SERA → 05 HANA → "HEADWIND" 단어 인서트 |
| CHORUS 1 | 0:42–1:08 | 그룹 회전 → 5분할 → 틴트 클로즈업 → 패턴 → 투샷, 글리치·플래시 |
| VERSE 2 | 1:08–1:36 | SERA, HANA → 투샷 |
| BREAK | 1:36–1:41 | 흰 배경 실루엣 |
| CHORUS 2 | 1:41–2:27 | 클로즈업 연타, 5분할, 패턴, 프로필 컷, 투샷 |
| BRIDGE | 2:27–2:38 | "SENSATION" → SERA(블루 톤) |
| FINAL | 2:38–3:32 | 가장 빠른 전환, 최대 강도 |
| OUTRO | 3:32–3:39 | 반짝이 실루엣 → 엔딩 타이틀 |

구간 경계는 음원의 에너지 곡선을 분석해 8마디 단위에 맞췄습니다. 각 구간 이름은 `CTRL` 레이어에 마커로, 마디 번호는 `AUDIO` 레이어에 마커로 들어 있습니다.

## AE 안에서 수정하기

- **글리치:** `CTRL › Glitch` 슬라이더 키가 띠 글리치(`FX_GlitchBand_*` 조정 레이어)의 세기를 정합니다. 0이면 꺼집니다.
- **연출 강도:** `CTRL` 레이어의 `Intensity` 슬라이더(구간별 홀드 키)가 파티클, 빛 번짐, 빛줄기, 비트 펄스의 세기를 한꺼번에 조절합니다.
- **비트 펄스:** `CTRL › BeatPulse`는 BPM 표현식입니다. 모든 캐릭터의 스케일과 흔들림이 이 값을 참조합니다.
- **렌즈 플레어:** `FX_LensFlare` 레이어의 Flare Center/Brightness 키를 고치세요. 시점은 `timeline.py`의 `flares()`에서 정합니다.
- **글로우:** 캐릭터 테두리 글로우는 각 캐릭터 레이어의 Drop Shadow입니다. 밝은 Sera는 하얗게 날아가지 않도록 `timeline.py`의 `glow` 값으로 약하게 했습니다. 화면 전체 글로우는 `GRADE_Glow` 조정 레이어입니다.
- **바람 줄기:** `FX_Wind` 프리컴프(줄기 30개)를 각 컷에서 `FX_Wind`(뒤)와 `FX_Wind_Front`(앞)로 씁니다. 불투명도로 세기를 조절하세요.
- **캐릭터 이름:** `CARD_…` 텍스트 레이어에서 바로 고치거나, `tools/timeline.py`의 `CHARS`에서 고친 뒤 다시 생성하세요.
- **이미지 교체:** 고해상도 원화가 생기면 같은 파일 이름으로 `assets/chars`에 덮어쓰세요. 배치는 비율로 계산되므로 스크립트만 다시 실행하면 됩니다. 흉상의 얼굴 위치(`face`)와 얼굴 폭(`faceW`)이 달라졌다면 `timeline.py`에서 그 값만 고치면 됩니다.
- **가사 자막:** 가사가 없어 넣지 않았습니다. 마디 마커에 맞춰 텍스트 레이어를 추가하면 됩니다.

## 타이밍·컷 구성을 바꾸려면 (Python 3 필요)

```bash
cd tools
pip install ncnn numpy pillow
# realesrgan-ncnn-vulkan 릴리스 zip(github.com/xinntao/Real-ESRGAN/releases)의 models 폴더 경로를 넘깁니다
python3 extract_sheets.py <models 폴더>      # 설정화/합본에서 전신·흉상 추출 + AI 4배 업스케일 (assets/src -> assets/chars)
# timeline.py 에서 SECTIONS / SHOTS / FRAME / CHARS 수정 후
python3 build_jsx.py                         # ../MV_HeadwindSensation.jsx 재생성
python3 render_preview.py ../preview/test.mp4 --from 40 --to 70   # 구간 미리보기 (numpy, Pillow, ffmpeg 필요)
PREVIEW_SCALE=0.6667 python3 render_preview.py ../preview/test.mp4  # 1280x720로 렌더링
```

미리보기는 AE 결과물과 같은 타임라인과 배치 계산을 쓰지만, 글로우·블러·폰트는 근사치입니다.
