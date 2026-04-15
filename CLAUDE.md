# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

**YT-Dub** — YouTube 영상 자막을 Claude API로 한국어 번역하고 OpenAI TTS로 더빙 음성을 생성하여 원본 영상과 동기화 재생하는 웹앱. 설계 문서는 `docs/youtube-dubbing-instruction.md`에 있음 (구현 시 기준으로 삼을 것).

## Stack

- **Backend**: Python 3.13 / FastAPI (async) / SQLite (aiosqlite) / Anthropic SDK / OpenAI SDK / youtube-transcript-api
- **Frontend**: Next.js 16 (App Router, src-dir) / React 19 / TypeScript / Tailwind v4
- **Frontend caveat**: `frontend/AGENTS.md`는 "이 Next.js는 아는 그거와 다르다 — 변경사항은 `node_modules/next/dist/docs/`를 먼저 읽으라"고 경고함. 새 기능을 쓰기 전에 그 docs를 확인할 것.

## Commands

### Backend (cwd = `backend/`)
```bash
source venv/bin/activate              # venv는 Python 3.13
pip install -r requirements.txt
cp .env.example .env                  # API 키 채우기
./venv/bin/python -m app.main         # 개발 서버 (localhost:9000)
# or
./venv/bin/uvicorn app.main:app --reload --port 9000
```

### Frontend (cwd = `frontend/`)
```bash
cp .env.local.example .env.local      # NEXT_PUBLIC_API_BASE=http://localhost:9000
npm install
npm run dev                           # localhost:3002
npx tsc --noEmit                      # 타입 체크
```

## Architecture

### Backend — 3-layer: Router → Service → External API/DB

- `app/routers/dubbing.py` — 더빙 API 엔드포인트 + `/api/audio/...` 파일 스트리밍
- `app/services/pipeline.py` — **잡 오케스트레이션**. `create_job()`이 asyncio 백그라운드 태스크를 띄우고, `JOBS: dict[str, JobState]`에 상태 저장. 상태는 `queued → extracting → translating → generating_tts → ready|failed`. 인메모리 저장이므로 서버 재시작 시 진행중 잡은 소실 (MVP 범위).
- `app/services/subtitle.py` — youtube-transcript-api 호출 + **의미 단위 병합**. 문장 종결부호(`.!?。！？`) 혹은 30초 초과 시 flush. `YouTubeTranscriptApi()` 인스턴스의 `.fetch()` API 사용 (클래스메서드 `get_transcript`가 아닌 신 API).
- `app/services/translator.py` — Claude에 **전체 자막을 한 번에** 넘겨 문맥 유지. 톤 프롬프트(`TONE_PROMPTS`)를 system에 주입. 응답은 JSON 배열 강제, 코드펜스 제거. 3회 exponential backoff 재시도. **캐시 키**: `video_id::tone::claude_model`.
- `app/services/tts.py` — OpenAI TTS 호출. ffprobe 없이 MP3 프레임 헤더를 파싱해 길이 추정 → 목표 duration ±20% 벗어나면 `speed` 조정 후 1회 재시도. 세그먼트별로 `audio_cache/{video_id}_{tone}_{voice}/{segment_id}.mp3` 저장, 존재 시 재사용.
- `app/services/sync.py` — 프론트가 그대로 소비하는 `DubbingResult` 조립 (segments + total_duration).
- `app/db/cache.py` — SQLite 두 테이블: `translation_cache`(번역 재사용), `dubbing_history`(UI용 목록).

### Frontend — Client-heavy SPA 한 페이지

- `src/app/page.tsx` — `'use client'`. start → 1.5초 주기 status 폴링 → ready 시 result 페치.
- `src/hooks/useYouTubePlayer.ts` — IFrame API를 동적 로드 (`https://www.youtube.com/iframe_api`), player 핸들과 200ms 간격 `currentTime`을 반환. 전역 `window.YT`를 공유하므로 로더는 모듈 싱글톤.
- `src/hooks/useDubbingAudio.ts` — `currentTime`이 바뀔 때마다 해당 세그먼트를 찾아 `HTMLAudioElement`로 재생. 세그먼트 경계에서만 `src`와 `currentTime` 재설정 (매 틱마다가 아님).
- 원음 볼륨은 YouTube `setVolume(0-100)`, 더빙 볼륨은 `audio.volume(0-1)` — **서로 독립 제어**.

### 데이터 흐름
```
URL → /api/dubbing/start → job_id
polling /api/dubbing/status/{id} (progress)
ready → /api/dubbing/result/{id} → { segments: [{start, duration, translated_text, audio_url, ...}] }
audio_url ← /api/audio/{video_id}/{tone}/{voice}/{segment_id}.mp3 (FileResponse)
```

## 주의사항

- **macOS**: `python` 대신 `python3`, `pip` 대신 `pip3`. 백엔드 커맨드는 항상 `./venv/bin/...`로 명시 호출 권장.
- **외부 API 호출**은 서비스 레이어 어디든 반드시 try/except + 재시도(3회 exponential backoff). 이 패턴이 `translator.py`, `tts.py`에 이미 구현되어 있으니 신규 외부 API 추가 시 동일 패턴 따를 것.
- **API 응답 포맷**은 `{success, data, error}` 표준 (`ApiResponse` 스키마). 새 엔드포인트도 이 구조를 지킬 것.
- **캐시 무효화**는 `DELETE /api/dubbing/cache/{video_id}` — 동일 영상 재번역이 필요할 때 호출.
- 번역 캐시가 있으면 Claude API를 타지 않으므로, 번역 로직을 바꿨다면 캐시를 지우고 재실행해야 변경이 반영됨.

## bkit Workflow

이 프로젝트는 bkit **Dynamic** 레벨로 설정됨 (`docs/.pdca-status.json`). 새 기능은 PDCA 사이클 (`/pdca plan → design → do → analyze → report`)로 진행, 설계 문서는 `docs/02-design/` 아래에 배치.
