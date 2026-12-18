---
name: reel-remix
description: 인스타그램 릴스/쇼츠/틱톡 같은 레퍼런스 영상 URL이나 파일을 분석해서 같은 구조·리듬·자막 스타일의 새 영상(9:16 mp4)을 만들어 준다. "이 릴스 같은 영상 만들어줘", "레퍼런스 영상 기반으로 제작" 같은 요청에 사용.
---

# reel-remix

레퍼런스 릴스를 **복제**하지 않고, 구조(훅 → 전개 → 마무리), 컷 리듬, 자막 스타일, 길이를 뽑아 사용자의 주제/소재로 **새 영상**을 만든다.
원본 영상·음원·얼굴·로고를 그대로 재사용하지 않는다. 재사용 가능한 것은 "형식"뿐이다.

## 워크플로

### 1. 입력 확인
- 레퍼런스: URL 또는 로컬 파일
- 새 영상의 주제/메시지, 사용할 소재(이미지·클립, 없으면 텍스트+배경 위주), 언어, 목표 길이
- 부족하면 한 번에 묶어서 질문. 답이 없으면 기본값(한국어, 9:16, 15~30초)으로 진행.

### 2. 레퍼런스 분석
```bash
bash scripts/analyze_reel.sh <URL_or_file> <workdir>
```
산출물(`<workdir>`):
- `ref.mp4` 원본(분석 전용, 최종 결과물에 넣지 않음)
- `info.json` 길이/해상도/fps
- `scenes.txt` 컷 전환 시각
- `frames/` 컷별 대표 프레임 → **직접 Read로 열어 보고** 화면 구성, 자막 위치/폰트 느낌, 색감 파악
- `audio.wav`, `audio.json`(BPM, 비트 시각, 구간별 음량) → 컷 전환을 비트에 맞추고 BGM 음량 곡선 참고
- 가능하면 `transcript.txt`(whisper 설치 시)

다운로드가 막히면(로그인 필요, 429) 사용자에게 **휴대폰 화면녹화 파일** 업로드를 요청한다.
- 화면녹화는 보통 소리가 없다 → BPM은 무시하고, 화면의 음악 제목 표시로 분위기를 판단한다.
- 한 녹화에 릴스가 여러 개일 수 있다 → `ffmpeg -vf fps=1/8,tile=6x2`로 시트를 만들어 구분한다.
- 계정 프리셋(`style_presets.json`, 예: `fb.awon`)이 있으면 우선 사용한다.
- 레퍼런스가 실제 인물 토킹헤드면, 사용자에게 직접 촬영한 영상을 받아 `media`로 쓰는 것이 품질이 가장 좋다.

### 2-b. 계정 단위 일괄 분석
```bash
bash scripts/fetch_profile.sh <username> <outdir> <로그인 브라우저: chrome|safari|Dia|Arc…|cookies.txt> [개수=30]
```
- 인스타는 비로그인 계정 조회를 막는다(yt-dlp도 계정 페이지 미지원) → gallery-dl + 사용자가 **로그인해 둔 브라우저**의 쿠키를 쓴다. 쿠키는 이 용도로만 쓰고 작업 후 지운다.
- Dia/Arc 같은 Chromium 계열은 `scripts/export_cookies.py`가 instagram.com 쿠키만 꺼낸다(키체인 허용 창 → "허용").
- 결과: `reels/*.mp4` + `*.mp4.json`(게시글·좋아요·날짜), `analysis_<id>/`, `summary.tsv`(한눈에 보기).
- 릴스를 **유형별로 나눠**(게시글 첫 줄·컷 수로 구분) 유형마다 길이/컷 간격/훅 문형/자막 위치를 집계해 프리셋으로 만든다. 프레임은 `ffmpeg -vf fps=0.5,scale=180:-2,tile=8x3`로 한 장 시트를 만들어 Read로 확인.

### 3. 스타일 시트 작성 (`<workdir>/style.json`)
분석 결과를 아래 형태로 정리하고 사용자에게 한 번 보여 준다.
```json
{
  "duration": 20, "aspect": "9:16", "fps": 30,
  "structure": [
    {"t": [0,2],  "role": "hook",   "note": "큰 질문형 자막"},
    {"t": [2,15], "role": "body",   "note": "컷 3~4초, 자막 하단 중앙"},
    {"t": [15,20],"role": "cta",    "note": "팔로우 유도"}
  ],
  "caption": {"font": "NanumSquareBold", "size": 64, "color": "#FFFFFF", "stroke": "#000000", "position": "bottom-center"},
  "palette": ["#111111", "#FFD400"],
  "transitions": "hard cut"
}
```

### 4. 스크립트/장면 설계 (`<workdir>/scenes.json`)
`structure`에 맞춰 새 주제로 장면을 쓴다. 각 장면: `text`(자막), `duration`, `media`(이미지/클립 경로, 없으면 `bg` 색/그라디언트), `zoom`(옵션).
```json
{"scenes":[{"text":"왜 아무도 말 안 해줄까?","duration":2.0,"bg":"#111111"},
           {"text":"핵심 1","duration":3.5,"media":"assets/a.jpg","zoom":true}],
 "style":"style.json","audio":"assets/bgm.mp3","audio_volume":0.35,"voiceover":"assets/vo.mp3","out":"out.mp4"}
```
자막은 한 화면 2줄·줄당 12자 내외로 짧게. 훅은 첫 1.5초 안에.

### 4-b. 토킹헤드면 자막을 말에 맞춰 자동 생성 (필수)
```bash
python3 scripts/auto_captions.py <workdir>/clips/talk.mp4 <workdir>/scenes.json [줄당 글자=16]
```
음성 인식 단어 시간으로 자막이 **말하는 순간 나오고 다음 말 전에 바뀐다**(고정 2초 자막은 말과 어긋나서 밤티의 주원인). 결과의 `text` 인식 오타만 사용자 대본에 맞게 고치고 `duration`은 건드리지 않는다. 필요하면 `title`, `pip`, `*` 강조를 추가.

### 5. 렌더 (밤티 방지 기본값 내장)
움직이는 그라데이션 배경, 줄별 페이드업 자막+그림자, 번호 뱃지(`num`), 장면 전환(xfade), 비네팅·그레인이 기본. 장면별 `colors:[c0,c1]`, `accent`, `num` 지정.
```bash
python3 scripts/render_video.py <workdir>/scenes.json
```
ffmpeg만으로 렌더(이미지 켄번스 줌, 배경색, 자막 번인, BGM 믹스). 한글 폰트는 자동 탐색(Noto/Nanum), 없으면 `fc-list :lang=ko` 확인 후 설치.

### 밤티 방지 체크리스트 (렌더 전후 꼭 확인)
참고: `viral-video-animated-captions`, `short-form-video`(retention-pacing), ecc `video-editing` 스킬의 규칙 중 이 스킬에 맞는 것만 반영.
- **첫 프레임 = 가장 좋은 장면 + 훅 자막이 이미 떠 있음**(검은 화면에서 페이드인 금지). 렌더러가 첫 자막은 0프레임부터 보이게 처리.
- **3초 안에 훅, 8초 안에 '이 영상이 뭘 주는지'**가 드러나야 한다. 인사·자기소개로 시작 금지.
- **자막은 말과 동기화**(4-b), 한 화면 3~6어절, 0.7초 미만 자막 금지, 긴 줄은 자동 축소되지만 16자 이내 권장.
- **안전영역**: 1080×1920에서 위 ~120px, 아래 ~310px(릴스 캡션·음악 바)에 핵심 글자 금지. 자막 y 0.55~0.70, 상단 제목 y≈0.05 유지.
- **음량**: 최종 -14 LUFS로 자동 정규화. 목소리 위 BGM은 `audio_volume` 0.1~0.2 + 자동 덕킹.
- **화질**: CRF 18·30fps·AAC 48kHz·faststart로 내보냄(인스타 재압축 대비). 원본 소재는 가능한 고화질(4K/1080p) 사용.
- **컷 리듬**: 과정·시연형은 2~3초마다 컷, 원테이크는 자막·예시 사진(pip)으로 2~4초마다 화면 변화.
- **루프**: 마지막 장면이 첫 장면과 이어지게(과정형은 결과를 맨 앞에 1~2초).

### 6. 검수
- 결과 mp4에서 `ffmpeg -ss N -frames:v 1`로 프레임 3~4장 추출해 Read로 확인 (자막 잘림, 폰트 깨짐, 안전영역).
- 길이/해상도 `ffprobe`로 확인.
- 문제 있으면 scenes.json 수정 후 재렌더. 결과 경로를 사용자에게 전달.

## 템플릿 (templates/)
`story_customer.json`, `story_values.json`(원테이크+자막), `consult_process.json`, `before_after.json`(여러 클립), `tips_motion.json`(촬영 없이),
`info_talk.json`(원테이크+상단 고정 제목+예시 사진), `tip_demo.json`(빠른 컷 팁), `tutorial_steps.json`(제목 카드+단계 자막), `recruit.json`(모델 모집). 사용자의 클립을 `clips/`에 넣고 파일명·자막·길이만 바꿔 렌더.
이모지는 영상 자막에서 자동으로 빠지고 하트류는 ♥로 바뀐다. 긴 줄은 화면 폭에 맞게 글자 크기가 자동으로 줄어든다.
렌더 옵션: `title`(원테이크/장면 상단 고정 제목), `captions[].pip`(그 자막 동안 왼쪽 아래 예시 사진), `cap:"title"`(큰 제목 카드), `*`로 시작하는 줄 = 노랑 강조.

대본이 필요하면 `templates/scripts_examples.md`의 A~D 형식을 따라 사용자 상황에 맞게 새로 쓴다(레퍼런스 문장 복사 금지).
렌더 전 `setup.sh`로 ffmpeg·한글 글꼴(나눔고딕/명조)을 준비한다. Mac brew 기본 `ffmpeg`엔 자막 기능(drawtext)이 없어 `ffmpeg-full`을 쓴다(렌더러가 자동 선택).

## 프리셋 고르기
- `fb.awon`: 디자이너 본인 토킹헤드 스토리텔링
- `fb.awon-process`: 상담 → 시술 과정 설명 → 결과 공개 (결과를 맨 앞에 1~2초 먼저 보여주고 루프)
- `before-after`: 손님 비포/애프터 변신 (대화 훅 → 하드 컷 → 자막 없는 애프터 공개)
- `fb.awon-info`: 📢 정보형 팁 토킹헤드 (상단 고정 제목 + 예시 사진)
- `fb.awon-tipdemo`: 팁 문장을 시술 클로즈업 빠른 컷에 얹기 (~20초)
- `fb.awon-tutorial`: 집에서 따라하기 (제목 카드 + 단계 자막, 말 없음)
- `fb.awon-recruit`: 모델 모집 (계정에서 반응이 가장 큰 유형)
- `talking-head-caption`: 일반 토킹헤드
사용자가 비포/애프터 클립을 주면 `media`로 순서대로 넣고, 애프터 구간은 `text`를 비운다.

## 음악
- 인기곡(예: 시즌송)은 파일로 넣지 말고, 업로드할 때 인스타 앱의 음악 기능으로 추가하라고 안내한다.
- 레퍼런스 음원은 쓰지 않는다. BPM이 비슷한(±10) 무료/보유 음원을 `audio`로 지정하고 컷 길이를 `beat_times` 간격에 맞춘다.
- `voiceover`를 주면 BGM이 목소리 구간에서 자동으로 줄어든다(ducking). 없으면 BGM만 `audio_volume`으로 깔린다.

## 주의
- 저작권: 원본 영상/음악/인물을 결과물에 쓰지 않는다. BGM은 사용자가 가진 음원이나 무료 음원만.
- 인스타 게시용 최종 업로드는 사용자가 직접 한다.
