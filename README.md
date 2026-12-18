# reel-to-video

릴스/쇼츠 레퍼런스를 분석해 같은 형식의 새 영상을 만드는 Claude Code 스킬.

## 설치
```bash
git clone <this-repo> && cp -r reel-to-video/skills/reel-to-video ~/.claude/skills/
```
Claude Code에서 `이 릴스 기반으로 영상 만들어줘 <URL>` 또는 `/reel-to-video`.

## 구성
- `scripts/analyze_reel.sh` 릴스 1개 분석 (컷, 프레임, 오디오, 자막)
- `scripts/fetch_profile.sh` 계정 전체 릴스 일괄 수집/분석 (cookies.txt 권장)
- `scripts/render_video.py` scenes.json → mp4 (ffmpeg)
- `style_presets.json` 분석으로 얻은 스타일 프리셋
- Actions 탭 → render-video 로 GitHub에서 바로 렌더

필요: ffmpeg, python3, yt-dlp. 원본 영상은 분석용이며 결과물에 재사용하지 않는다.
