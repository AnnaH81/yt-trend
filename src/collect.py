"""YouTube Data API v3 수집기.  사용: YOUTUBE_API_KEY=... python src/collect.py
- 인물별 검색(search.list, 비쌈: 100 units) + 공식 채널 업로드(playlistItems, 1 unit)
- 전일 스냅샷에 있던 최근 영상은 조회수만 다시 갱신 (급등 계산용)
- 길이 180초 이하 후보는 youtube.com/shorts/<id> 로 쇼츠 여부 확인
- 결과: data/YYYY-MM-DD.json (KST 날짜).  쿼터 사용량을 마지막에 출력."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from scoring import is_short_by_duration

ROOT = Path(__file__).parent.parent
KST = timezone(timedelta(hours=9))
API = "https://www.googleapis.com/youtube/v3/"
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
LOOKBACK_HOURS = 72          # 검색 대상: 최근 N시간 업로드
TREND_CATEGORY = "24"        # YouTube 카테고리: 엔터테인먼트
MAX_SEARCH_CALLS = 20        # search.list 호출 상한 (20 × 100 = 2,000 units)
quota = {"units": 0, "search_calls": 0}

def api_get(endpoint: str, params: dict, cost: int):
    """키는 환경변수 YOUTUBE_API_KEY (헤더로 전송). 클라우드 프록시가 키를 주입하는 환경이면 비워도 동작."""
    key = os.environ.get("YOUTUBE_API_KEY", "proxy-injected")
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"x-goog-api-key": key, "Accept": "application/json"})
    quota["units"] += cost
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as ex:
            body = ex.read().decode("utf-8", "ignore")[:300]
            if ex.code in (500, 502, 503) and attempt < 2:
                time.sleep(2 ** attempt); continue
            if ex.code == 403 and "quota" in body.lower():
                raise SystemExit(f"쿼터 초과: {body}")
            raise SystemExit(f"API 오류 {ex.code} ({endpoint}): {body}")

def build_queries(p):
    qs = list(p["aliases"])
    ctx = (p["context_words"] or [""])[0]
    qs += [f"{a} {ctx}".strip() for a in p["ambiguous_aliases"]]   # '진영' 단독 검색 방지
    return list(dict.fromkeys(qs))

def search_ids(q, after_iso):
    if quota["search_calls"] >= MAX_SEARCH_CALLS:
        print(f"  (search 상한 도달, 건너뜀: {q})"); return []
    quota["search_calls"] += 1
    d = api_get("search", {"part": "id", "type": "video", "q": q, "regionCode": cfg["region"],
                           "relevanceLanguage": "ko", "videoDuration": "short",   # 4분 미만 → 이후 180초로 재필터
                           "publishedAfter": after_iso, "order": "viewCount", "maxResults": 25}, 100)
    return [i["id"]["videoId"] for i in d.get("items", []) if i.get("id", {}).get("videoId")]

def uploads_ids(channel_id):
    pl = "UU" + channel_id[2:]       # 채널 업로드 재생목록
    d = api_get("playlistItems", {"part": "contentDetails", "playlistId": pl, "maxResults": 25}, 1)
    return [i["contentDetails"]["videoId"] for i in d.get("items", [])]

def fetch_videos(ids):
    out = {}
    ids = list(dict.fromkeys(ids))
    for i in range(0, len(ids), 50):
        d = api_get("videos", {"part": "snippet,contentDetails,statistics", "id": ",".join(ids[i:i+50])}, 1)
        for it in d.get("items", []):
            s, c, st = it["snippet"], it["contentDetails"], it.get("statistics", {})
            out[it["id"]] = {"id": it["id"], "title": s.get("title", ""), "description": s.get("description", "")[:500],
                "tags": s.get("tags", []), "channel_id": s.get("channelId", ""), "channel_title": s.get("channelTitle", ""),
                "published_at": s.get("publishedAt", ""), "duration": c.get("duration", ""),
                "views": int(st.get("viewCount", 0))}
    return out

def is_shorts_page(vid):
    """/shorts/<id> 가 리다이렉트 없이 200이면 쇼츠. 확인 실패 시 None."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    op = urllib.request.build_opener(NoRedirect)
    try:
        with op.open(urllib.request.Request(f"https://www.youtube.com/shorts/{vid}", method="HEAD",
                     headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
            return r.status == 200
    except urllib.error.HTTPError as ex:
        return False if ex.code in (301, 302, 303, 307, 308, 404) else None
    except Exception:
        return None

def latest_prev_snapshot(today_name):
    files = sorted(f for f in (ROOT / "data").glob("20*.json") if f.stem < today_name)
    return (json.loads(files[-1].read_text(encoding="utf-8")), files[-1]) if files else ([], None)

def collect_trend(now, today):
    """YouTube 인기 차트(한국·엔터테인먼트)의 쇼츠. 인물과 무관한 전체 흐름용. 결과: data/trend/YYYY-MM-DD.json"""
    folder = ROOT / "data" / "trend"
    files = sorted(f for f in folder.glob("20*.json") if f.stem < today)
    prev = {v["id"]: v for v in json.loads(files[-1].read_text(encoding="utf-8"))} if files else {}
    d = api_get("videos", {"part": "id", "chart": "mostPopular", "regionCode": cfg["region"],
                           "videoCategoryId": TREND_CATEGORY, "maxResults": 50}, 1)
    out = []
    for v in fetch_videos([i["id"] for i in d.get("items", [])]).values():
        if not is_short_by_duration(v["duration"], cfg["short_max_seconds"]):
            continue
        old = prev.get(v["id"])
        v["is_shorts_page"] = bool(is_shorts_page(v["id"]))
        v["prev_views"] = old["views"] if old else None
        v["prev_collected_at"] = old.get("collected_at") if old else None
        v["collected_at"] = now.isoformat().replace("+00:00", "Z")
        out.append(v)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{today}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"전체 인기 쇼츠 저장: {len(out)}개")

def main():
    now = datetime.now(timezone.utc)
    today = now.astimezone(KST).strftime("%Y-%m-%d")
    after = (now - timedelta(hours=LOOKBACK_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    prev, prev_file = latest_prev_snapshot(today)
    prev_views = {v["id"]: v for v in prev}
    ids = []
    for p in cfg["people"]:
        for q in build_queries(p):
            got = search_ids(q, after); ids += got
            print(f"[{p['name']}] '{q}' → {len(got)}건")
        for ch in p["official_channel_ids"]:
            ids += uploads_ids(ch)
    # 전일 스냅샷의 최근 영상도 조회수 갱신 (7일 이내)
    for v in prev:
        if (now - datetime.fromisoformat(v["published_at"].replace("Z", "+00:00"))).days < 7:
            ids.append(v["id"])
    vids = fetch_videos(ids)
    print(f"상세 조회: {len(vids)}개")
    prev_time = None
    if prev_file:
        prev_time = prev[0].get("collected_at") if prev else None
    out = []
    for v in vids.values():
        if not is_short_by_duration(v["duration"], cfg["short_max_seconds"]):
            continue                       # 180초 초과는 저장하지 않음
        v["is_shorts_page"] = bool(is_shorts_page(v["id"]))
        old = prev_views.get(v["id"])
        v["prev_views"] = old["views"] if old else None
        v["prev_collected_at"] = old.get("collected_at") if old else None
        v["collected_at"] = now.isoformat().replace("+00:00", "Z")
        out.append(v)
    (ROOT / "data").mkdir(exist_ok=True)
    path = ROOT / "data" / f"{today}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {path} ({len(out)}개, 쇼츠 확인 {sum(v['is_shorts_page'] for v in out)}개) · 쿼터 약 {quota['units']} units")
    try:
        collect_trend(now, today)
    except SystemExit as ex:               # 인기 차트 실패가 인물 수집 결과를 버리게 하지 않음
        print(f"전체 인기 쇼츠 수집 실패: {ex}")

if __name__ == "__main__":
    if "--trend-only" in sys.argv:
        t = datetime.now(timezone.utc)
        collect_trend(t, t.astimezone(KST).strftime("%Y-%m-%d"))
    else:
        main()
