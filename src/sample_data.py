"""샘플 데이터 (실제 영상 아님!). API 키 연결 전 화면·로직 검증용."""
import random
from datetime import datetime, timedelta, timezone

def make_sample(now: datetime, day_seed: int = 0):
    random.seed(7 + day_seed)
    boost = lambda: random.uniform(0.55, 1.45)
    def v(i, title, ch, dur, hrs_ago, views, prev_ratio, desc="", tags=None, cid=None):
        pub = now - timedelta(hours=hrs_ago)
        return {
            "id": f"SAMPLE{i:03d}", "title": title, "description": desc, "tags": tags or [],
            "channel_title": ch, "channel_id": cid or f"UC_sample_{ch}",
            "published_at": pub.isoformat().replace("+00:00", "Z"),
            "duration": dur, "views": int(views * boost()),
            "prev_views": None,
            "is_shorts_page": dur not in ("PT2M50S",),  # 샘플: 일부만 가로 영상
        }
    out = [
        v(1, "미미미누 웃참 챌린지 #shorts", "예능클립A", "PT0M45S", 20, 820000, 0.35),
        v(2, "미미미누 신작 먹방 하이라이트", "예능클립B", "PT0M58S", 30, 410000, 0.5),
        v(3, "미미미누 풀버전 리액션", "미누채널", "PT12M10S", 40, 300000, 0.6),   # 길이 초과 → 제외
        v(4, "갓세븐 진영 예능 출연 비하인드 shorts", "GOT7클립", "PT0M52S", 18, 1250000, 0.3, tags=["갓세븐"]),
        v(5, "박진영 갓세븐 팬미팅 직캠", "팬캠", "PT1M20S", 26, 640000, 0.45, tags=["GOT7"]),
        v(6, "히데오 근황 갓세븐 진영 일상", "일상로그", "PT2M50S", 12, 380000, 0.4, tags=["갓세븐"]),  # 가로 3분 이하
        v(7, "유바비 ㅋㅋㅋ 레전드 장면", "웃긴영상", "PT0M30S", 8, 210000, None),   # 문맥어 없음 → 확인 필요
        v(8, "JYP 박진영 대표 신인 오디션 심사", "JYP공식", "PT0M59S", 10, 2300000, 0.2),  # 제외 대상
        v(9, "박진영 프로듀서 한마디 #shorts", "음악클립", "PT0M40S", 9, 900000, 0.3),    # 제외 대상
        v(10, "존박 라이브 한 소절 shorts", "음악하이라이트", "PT0M48S", 22, 730000, 0.4),
        v(11, "John Park 존박 인터뷰 비하인드", "토크클립", "PT1M30S", 36, 290000, 0.7),
        v(12, "존박 요리 도전기 쇼츠", "예능클립A", "PT0M55S", 15, 540000, 0.38),
        v(13, "진영 민들레 영상", "자연채널", "PT0M40S", 6, 90000, None),             # 진영만 있고 문맥 없음 → 매칭 안 됨
    ]
    for x in out:
        x['prev_views'] = int(x['views'] * random.uniform(0.3, 0.7)) if x['id'] not in ('SAMPLE007',) else None
    return out
