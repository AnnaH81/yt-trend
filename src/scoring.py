"""분석 로직: 쇼츠 판별(180초 이하), 인물 매칭(동명이인 처리), 급등 점수."""
import re, math
from datetime import datetime, timezone

_ISO = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")

def parse_duration(iso: str) -> int:
    m = _ISO.match(iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s

def is_short_by_duration(iso: str, max_sec: int = 180) -> bool:
    sec = parse_duration(iso)
    return 0 < sec <= max_sec

def _text(v: dict) -> str:
    return " ".join([v.get("title", ""), v.get("description", ""),
                     " ".join(v.get("tags", [])), v.get("channel_title", "")])

def match_person(v: dict, p: dict):
    """반환: (status, matched_alias)  status: 'match' | 'review' | None"""
    text = _text(v)
    low = text.lower()
    # 1) 제외어: 하나라도 있으면 즉시 제외 (JYP 박진영 등)
    if any(w.lower() in low for w in p["exclude_words"]):
        return None, None
    # 2) 공식 채널이면 키워드 없이 포함
    if v.get("channel_id") in p["official_channel_ids"]:
        return "match", "official"
    has_ctx = any(w.lower() in low for w in p["context_words"])
    # 3) 모호하지 않은 별칭
    for a in p["aliases"]:
        if a.lower() in low:
            # 별칭이 다른 뜻일 수 있으면(문맥어 설정이 있는 인물) 문맥 없으면 '확인 필요'
            if p["context_words"] and not has_ctx:
                return "review", a
            return "match", a
    # 4) 모호한 별칭(진영/박진영)은 문맥어가 있어야 함
    for a in p["ambiguous_aliases"]:
        if a.lower() in low and has_ctx:
            return "match", a
    return None, None

def hours_since(iso_ts: str, now: datetime) -> float:
    t = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return max((now - t).total_seconds() / 3600, 0.5)

def surge_score(cur_views: int, prev_views, published_at: str,
                now: datetime, prev_time: datetime | None):
    """급등 점수 = 시간당 증가 조회수.
    어제 스냅샷이 있으면 (오늘-어제)/경과시간, 없으면 업로드 후 평균 VPH(첫날 대체)."""
    if prev_views is not None and prev_time is not None:
        hrs = max((now - prev_time).total_seconds() / 3600, 0.5)
        return (cur_views - prev_views) / hrs, "delta"
    return cur_views / hours_since(published_at, now), "vph"

def fmt_num(n: float) -> str:
    n = float(n)
    if n >= 1e8: return f"{n/1e8:.1f}억"
    if n >= 1e4: return f"{n/1e4:.1f}만"
    return f"{int(n):,}"
