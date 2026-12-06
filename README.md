# YouTube 숏폼 트렌드 모니터

- `config.json` : 모니터링 인물/별칭/제외어, 쇼츠 기준(180초)
- `src/scoring.py` : 쇼츠 판별, 동명이인 매칭, 급등 점수
- `src/build_site.py` : 3단 사이트(메인→키워드→일별) 생성. `python src/build_site.py --sample`
- `docs/` : 생성된 정적 사이트 (GitHub Pages 용)
- `data/` : 일별 스냅샷 `YYYY-MM-DD.json` (실데이터 수집 후 저장)

상태: `src/collect.py` 작성 완료(모의 API로 검증, 실키 미검증). 사용: `YOUTUBE_API_KEY=... python src/collect.py TODO: `src/collect.py` (YouTube Data API v3 수집, 키는 환경변수 YOUTUBE_API_KEY), shorts URL 확인, GitHub Actions 일일 실행TODO: `src/collect.py` (YouTube Data API v3 수집, 키는 환경변수 YOUTUBE_API_KEY), shorts URL 확인, GitHub Actions 일일 실행 python src/build_site.py`
TODO: GitHub Actions 일일 실행 + Pages 게시
