# YouTube Auto Dubbing (YT-Dub) — 프로젝트 지시서

## 1. 프로젝트 개요

유튜브 영상의 자막을 추출하여 Claude API로 고품질 한국어 번역 후, TTS(Text-to-Speech)로 음성을 생성하여 원본 영상과 동기화 재생하는 웹 애플리케이션.

### 핵심 차별점
- 기존 확장 프로그램 대비 **Claude 기반 문맥 번역**으로 압도적 번역 품질
- 자막을 문장 단위가 아닌 **의미 단위로 병합** 후 번역 → 자연스러운 한국어
- 영상 주제에 맞는 **톤/스타일 프롬프트** 적용 가능

### 기술 스택
- **Backend:** Python 3.12+ / FastAPI
- **Frontend:** Next.js 15 (App Router) / TypeScript / Tailwind CSS / Shadcn UI
- **AI:** Anthropic Claude API (Sonnet 4.6) / OpenAI TTS API
- **DB:** SQLite (로컬, 번역 캐시용)
- **개발환경:** macOS / Cursor IDE + Claude Code

---

## 2. 프로젝트 구조

```
yt-dub/
├── backend/                    # FastAPI 백엔드
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI 앱 엔트리
│   │   ├── config.py           # 환경변수, API 키 설정
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── dubbing.py      # 더빙 API 엔드포인트
│   │   │   └── health.py       # 헬스체크
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── subtitle.py     # 자막 추출 서비스
│   │   │   ├── translator.py   # Claude 번역 서비스
│   │   │   ├── tts.py          # OpenAI TTS 서비스
│   │   │   └── sync.py         # 타임스탬프 동기화 서비스
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py      # Pydantic 모델
│   │   └── db/
│   │       ├── __init__.py
│   │       ├── database.py     # SQLite 연결
│   │       └── cache.py        # 번역 캐시 관리
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/
│       └── test_services.py
│
├── frontend/                   # Next.js 15 프론트엔드
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx        # 메인 페이지 (URL 입력 + 플레이어)
│   │   │   └── globals.css
│   │   ├── components/
│   │   │   ├── VideoPlayer.tsx      # YouTube 임베드 + 더빙 오디오 동기화
│   │   │   ├── UrlInput.tsx         # URL 입력 컴포넌트
│   │   │   ├── SubtitleView.tsx     # 번역 자막 표시 (원문/번역 토글)
│   │   │   ├── AudioControls.tsx    # 원음/더빙 볼륨 컨트롤
│   │   │   ├── ProgressBar.tsx      # 번역/TTS 진행 상태
│   │   │   └── SettingsPanel.tsx    # 음성 선택, 번역 톤 설정
│   │   ├── hooks/
│   │   │   ├── useYouTubePlayer.ts  # YouTube IFrame API 훅
│   │   │   └── useDubbing.ts        # 더빙 상태 관리 훅
│   │   ├── lib/
│   │   │   ├── api.ts               # 백엔드 API 클라이언트
│   │   │   └── utils.ts
│   │   └── types/
│   │       └── index.ts
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── next.config.ts
│
├── .cursorrules               # Cursor IDE 규칙
├── CLAUDE.md                  # Claude Code 지시서
└── README.md
```

---

## 3. 환경설정

### 3.1 Backend 환경설정

```bash
# 프로젝트 디렉토리 생성
mkdir -p yt-dub/backend yt-dub/frontend
cd yt-dub/backend

# Python 가상환경
python3 -m venv venv
source venv/bin/activate

# 의존성 설치
pip3 install --break-system-packages fastapi uvicorn youtube-transcript-api anthropic openai pydantic python-dotenv aiosqlite httpx
```

**backend/requirements.txt:**
```
fastapi>=0.115.0
uvicorn>=0.30.0
youtube-transcript-api>=0.6.3
anthropic>=0.43.0
openai>=1.60.0
pydantic>=2.10.0
python-dotenv>=1.0.0
aiosqlite>=0.20.0
httpx>=0.28.0
```

**backend/.env.example:**
```env
# API Keys
ANTHROPIC_API_KEY=sk-ant-xxxxx
OPENAI_API_KEY=sk-xxxxx

# Claude 번역 설정
CLAUDE_MODEL=claude-sonnet-4-6-20250514
CLAUDE_MAX_TOKENS=4096

# OpenAI TTS 설정
TTS_MODEL=tts-1
TTS_VOICE=nova
# 음성 옵션: alloy, ash, ballad, coral, echo, fable, nova, onyx, sage, shimmer

# 서버 설정
BACKEND_HOST=0.0.0.0
BACKEND_PORT=9000
FRONTEND_URL=http://localhost:3002

# 캐시 설정
CACHE_DB_PATH=./cache/translations.db
```

### 3.2 Frontend 환경설정

```bash
cd yt-dub/frontend

# Next.js 15 프로젝트 생성
npx create-next-app@latest . --typescript --tailwind --eslint --app --src-dir --no-import-alias

# 추가 의존성
npm install @radix-ui/react-slider lucide-react class-variance-authority clsx tailwind-merge

# Shadcn UI 초기화
npx shadcn@latest init
npx shadcn@latest add button input card slider tabs badge progress toast
```

### 3.3 Cursor Rules 파일

**.cursorrules:**
```
# YT-Dub 프로젝트 규칙

## 일반
- 한국어 주석 사용
- 모든 코드에 타입 힌트(Python) / TypeScript strict mode 적용
- 에러 핸들링 필수: try-except/try-catch로 모든 외부 API 호출 래핑
- 환경변수는 .env 파일에서 관리, 코드에 하드코딩 금지

## Backend (FastAPI)
- python3 사용 (macOS 환경)
- 비동기(async/await) 우선
- Pydantic v2 모델 사용
- 모든 API 응답은 표준 응답 포맷 사용: {"success": bool, "data": any, "error": str|null}
- 서비스 레이어 패턴: 라우터 → 서비스 → 외부 API

## Frontend (Next.js 15)
- App Router 사용
- Server Components 기본, 클라이언트 컴포넌트는 'use client' 명시
- Shadcn UI + Tailwind CSS
- 상태관리: React hooks (useState, useReducer)
- YouTube IFrame API는 클라이언트에서만 로드

## AI API 사용 규칙
- Claude API: 번역 전용, 자막 전체를 한 번에 전달하여 문맥 유지
- OpenAI TTS: 번역된 텍스트를 세그먼트별로 TTS 생성
- API 호출 실패 시 3회 재시도 (exponential backoff)
- 번역 결과는 SQLite에 캐시 (동일 영상 재요청 시 캐시 반환)
```

### 3.4 Claude Code 지시서

**CLAUDE.md:**
```markdown
# YT-Dub Claude Code 지시서

## 프로젝트 목적
유튜브 영상 자막 → Claude 한국어 번역 → TTS 음성 생성 → 동기화 재생 웹앱

## 핵심 원칙
1. 코드 변경 전 반드시 승인 요청
2. Backend/Frontend 동시에 영향받는 변경은 양쪽 모두 수정
3. 외부 API 호출은 반드시 에러 핸들링 + 재시도 로직 포함
4. 번역 캐시 활용하여 불필요한 API 호출 최소화

## 개발 순서 (Phase별)

### Phase 1: 자막 추출 + 번역 파이프라인
1. youtube-transcript-api로 자막 추출 (타임스탬프 포함)
2. 자막 세그먼트를 의미 단위로 병합 (문장이 잘린 경우 합치기)
3. Claude API로 문맥 번역 (전체 자막을 한 번에 전달)
4. 번역 결과를 원본 타임스탬프에 매핑
5. SQLite 캐시 저장

### Phase 2: TTS 음성 생성
1. 번역된 세그먼트별 OpenAI TTS 호출
2. 각 세그먼트의 음성 파일 생성 (MP3)
3. 원본 타임스탬프 기반 음성 타이밍 조정
4. 전체 더빙 오디오 병합 또는 세그먼트별 재생 준비

### Phase 3: 프론트엔드 플레이어
1. URL 입력 → 백엔드 API 호출 → 진행 상태 표시
2. YouTube IFrame API 임베드
3. 더빙 오디오 동기화 재생 (Web Audio API)
4. 원음/더빙 볼륨 독립 조절
5. 자막 표시 (원문/번역 토글)

### Phase 4: 고도화
1. 번역 톤 설정 (기술 발표, 일상 대화, 뉴스 등)
2. TTS 음성 선택 (남성/여성)
3. 재생 속도 동기화
4. 히스토리 관리 (이전 번역 목록)

## macOS 환경 주의사항
- python → python3 사용
- pip → pip3 사용
- 가상환경: source venv/bin/activate

## API 키 관리
- .env 파일에서 로드
- 절대 코드에 하드코딩하지 않기
- .gitignore에 .env 포함 필수
```

---

## 4. 핵심 서비스 설계

### 4.1 자막 추출 서비스 (subtitle.py)

```python
"""
자막 추출 서비스
- youtube-transcript-api로 CC 자막 추출
- 잘려진 문장을 의미 단위로 병합
- 타임스탬프 유지
"""

# 입력: YouTube URL 또는 video_id
# 출력: List[SubtitleSegment]
#   - SubtitleSegment: {text: str, start: float, duration: float}

# 병합 로직:
# 1. 연속된 세그먼트 중 문장이 끝나지 않은 것들을 합침
# 2. 마침표, 물음표, 느낌표로 끝나는 지점을 문장 경계로 판단
# 3. 병합된 세그먼트의 start = 첫 세그먼트 start, duration = 마지막 end - 첫 start
# 4. 하나의 병합 세그먼트가 30초를 넘지 않도록 제한
```

### 4.2 번역 서비스 (translator.py)

```python
"""
Claude 번역 서비스
- 전체 자막을 한 덩어리로 Claude에 전달 (문맥 유지)
- 시스템 프롬프트로 번역 톤/스타일 제어
- 번역 결과를 원본 타임스탬프에 매핑하여 반환
"""

# 번역 프롬프트 설계:
SYSTEM_PROMPT = """
당신은 전문 영상 번역가입니다. 다음 규칙을 따라 자막을 번역하세요:

1. 자연스러운 한국어 구어체로 번역합니다.
2. 기술 용어는 원어를 병기합니다. 예: "컨텍스트 엔지니어링(Context Engineering)"
3. 문장이 너무 길면 자연스럽게 나누되, 원본 세그먼트 번호는 유지합니다.
4. 말투는 '~합니다' 체를 기본으로 합니다.
5. 의역이 필요한 관용구는 의미를 살려 번역합니다.
6. 응답은 반드시 JSON 배열로만 반환합니다. 다른 텍스트 없이.

입력 형식:
[{"id": 0, "text": "original text"}, ...]

출력 형식:
[{"id": 0, "text": "번역된 텍스트"}, ...]
"""

# 톤 변형 프롬프트 (SettingsPanel에서 선택):
TONE_PROMPTS = {
    "tech_talk": "이 영상은 개발자 대상 기술 발표입니다. IT 전문 용어를 정확히 사용하세요.",
    "casual": "이 영상은 일상 브이로그입니다. 친근하고 편안한 말투로 번역하세요.",
    "news": "이 영상은 뉴스/시사 콘텐츠입니다. 격식체로 정확하게 번역하세요.",
    "education": "이 영상은 교육 콘텐츠입니다. 쉽고 명확하게 설명하는 톤으로 번역하세요.",
}

# 캐시 키: video_id + tone + claude_model 조합
# 동일 영상 + 동일 설정이면 캐시에서 즉시 반환
```

### 4.3 TTS 서비스 (tts.py)

```python
"""
OpenAI TTS 서비스
- 번역된 세그먼트별로 TTS 호출
- MP3 파일 생성 및 저장
- 세그먼트별 음성 길이 측정 → 타이밍 조정
"""

# OpenAI TTS API 호출:
# model: "tts-1" (Standard) 또는 "tts-1-hd" (고품질)
# voice: "nova" (기본, 여성) / "onyx" (남성) 등
# response_format: "mp3"
# speed: 0.8 ~ 1.2 (원본 세그먼트 duration에 맞춰 조정)

# 타이밍 조정 로직:
# 1. TTS 생성된 음성 길이 측정
# 2. 원본 세그먼트 duration과 비교
# 3. 차이가 크면 speed 파라미터 조정하여 재생성
# 4. 허용 오차: ±20%
```

### 4.4 동기화 서비스 (sync.py)

```python
"""
타임스탬프 동기화 서비스
- 원본 자막 타임스탬프 기반으로 더빙 오디오 재생 시점 계산
- 프론트엔드에서 사용할 동기화 데이터 생성
"""

# 출력 형식 (프론트엔드 전달용):
# {
#     "video_id": "rmvDxxNubIg",
#     "segments": [
#         {
#             "id": 0,
#             "start": 0.0,          # 재생 시작 시점 (초)
#             "duration": 3.5,       # 원본 세그먼트 길이
#             "original_text": "...",
#             "translated_text": "...",
#             "audio_url": "/api/audio/rmvDxxNubIg/0.mp3",
#             "audio_duration": 3.2  # TTS 음성 실제 길이
#         },
#         ...
#     ],
#     "total_duration": 600.0
# }
```

---

## 5. API 엔드포인트 설계

### Backend API

```
POST /api/dubbing/start
  Body: { "url": "https://youtube.com/watch?v=xxx", "tone": "tech_talk", "voice": "nova" }
  Response: { "success": true, "data": { "job_id": "uuid", "status": "processing" } }

GET /api/dubbing/status/{job_id}
  Response: { "success": true, "data": { "status": "translating|generating_tts|ready", "progress": 65 } }

GET /api/dubbing/result/{job_id}
  Response: { "success": true, "data": { 동기화 데이터 (4.4 참조) } }

GET /api/audio/{video_id}/{segment_id}.mp3
  Response: MP3 파일 스트리밍

GET /api/dubbing/history
  Response: { "success": true, "data": [이전 더빙 목록] }

DELETE /api/dubbing/cache/{video_id}
  Response: { "success": true }
```

---

## 6. 프론트엔드 흐름

```
1. 사용자가 YouTube URL 입력
2. POST /api/dubbing/start 호출
3. 폴링으로 /api/dubbing/status 확인 → ProgressBar 업데이트
4. status가 "ready"가 되면 /api/dubbing/result 호출
5. YouTube IFrame API로 영상 임베드
6. Web Audio API로 더빙 오디오 세그먼트 프리로드
7. 영상 재생 시 currentTime에 맞춰 해당 세그먼트 오디오 재생
8. 원음 볼륨: YouTube player.setVolume()로 조절
9. 더빙 볼륨: Web Audio API gainNode로 조절
```

---

## 7. 비용 최적화 전략

1. **번역 캐시**: 동일 video_id + tone 조합은 SQLite 캐시에서 반환 (Claude API 호출 0)
2. **Sonnet 사용**: Opus 대비 40% 저렴, 번역 품질 충분
3. **TTS Standard**: HD 대비 50% 저렴, 웹 재생 용도에 충분
4. **세그먼트 병합**: 짧은 자막을 합쳐서 TTS 호출 횟수 최소화
5. **Batch 처리**: 향후 여러 영상 동시 번역 시 Claude Batch API 적용 가능 (50% 할인)

### 예상 비용 (10분 영상 1개)
- 자막 추출: $0 (무료)
- Claude Sonnet 번역: ~$0.03 (~40원)
- OpenAI TTS Standard: ~$0.10 (~130원)
- **합계: 약 170원/영상**

---

## 8. 작업 우선순위 및 마일스톤

### MVP (1주차) — Phase 1 + 2
- [ ] 백엔드: 자막 추출 → 병합 → Claude 번역 → TTS 생성 파이프라인
- [ ] 테스트: `rmvDxxNubIg` 영상으로 번역 + 음성 생성 동작 확인
- [ ] CLI에서 실행 가능한 상태

### Player (2주차) — Phase 3
- [ ] 프론트엔드: URL 입력 → 진행 상태 → 플레이어
- [ ] YouTube IFrame + 더빙 오디오 동기화 재생
- [ ] 원음/더빙 볼륨 컨트롤

### 고도화 (3주차) — Phase 4
- [ ] 번역 톤 선택 UI
- [ ] TTS 음성 선택 UI
- [ ] 히스토리 관리
- [ ] 모바일 반응형 UI

---

## 9. 참고사항

- 이 프로젝트는 **개인 사용 목적**으로 먼저 구축
- YouTube Terms of Service 준수: 영상 다운로드 없이 IFrame API 임베드만 사용
- 자막 추출은 youtube-transcript-api (공개 API) 사용
- 생성된 TTS 오디오는 로컬 캐시에만 저장, 외부 배포 없음
