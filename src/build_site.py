"""3단 사이트 생성:  메인(키워드 3개) → 키워드 페이지(일별 목록) → 일별 리포트
사용: python src/build_site.py --sample   (샘플 3일치)
      python src/build_site.py            (data/YYYY-MM-DD.json 스냅샷 사용)"""
import json, sys, html, re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from scoring import *
from sample_data import make_sample

ROOT = Path(__file__).parent.parent
OUT = ROOT / "docs"
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
SAMPLE = "--sample" in sys.argv
KST = timezone(timedelta(hours=9))
e = html.escape

CSS = """
:root{--bg:#f6f6f4;--fg:#1d1d1b;--mut:#6b6b66;--card:#fff;--line:#e4e4df;--acc:#b82a14}
@media(prefers-color-scheme:dark){:root{--bg:#151514;--fg:#f0f0ec;--mut:#a0a09a;--card:#1f1f1d;--line:#32322f;--acc:#ff7a5c}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,"Noto Sans KR",sans-serif;background:var(--bg);color:var(--fg)}
main{max-width:880px;margin:0 auto;padding:24px 16px 60px}a{color:inherit;text-decoration:none}
h1{margin:0 0 4px;font-size:24px}h2{font-size:18px;margin:28px 0 10px}.sub{color:var(--mut);font-size:13px}
.crumb{font-size:13px;color:var(--mut);margin-bottom:14px}.crumb a{text-decoration:underline}
.banner{background:#fff4d6;color:#5c4400;border:1px solid #ecd48a;border-radius:8px;padding:10px 12px;margin:14px 0;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:18px}
.kw{display:block;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;transition:.15s}
.kw:hover{border-color:var(--acc);transform:translateY(-2px)}.kw h2{margin:0 0 6px;font-size:20px}
.kw .n{font-size:13px;color:var(--mut)}.kw .t{margin-top:12px;font-size:13px;border-top:1px solid var(--line);padding-top:10px}
.kw .go{margin-top:10px;color:var(--acc);font-size:13px;font-weight:600}
.day{display:flex;justify-content:space-between;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:8px}
.day:hover{border-color:var(--acc)}.day b{font-size:16px}.day .d2{font-size:13px;color:var(--mut)}.day .arrow{color:var(--acc)}
.bar{display:flex;gap:12px;align-items:center;margin:14px 0}label{font-size:13px;cursor:pointer}
.card{display:grid;grid-template-columns:28px 64px 1fr auto;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-bottom:8px}
h3.v a:hover{text-decoration:underline;color:var(--acc)}.thumb{text-decoration:none}
.rank{font-weight:700;color:var(--acc);text-align:center}.thumb{width:64px;height:64px;border-radius:8px;display:grid;place-items:center;color:#0006}
h3.v{margin:0;font-size:15px;line-height:1.35}.meta{margin:2px 0 4px;font-size:12px;color:var(--mut)}
.score{text-align:right}.score b{display:block;font-size:18px}.score small{color:var(--mut);font-size:11px}
.b{display:inline-block;font-size:11px;padding:1px 7px;border-radius:99px;margin-right:4px;border:1px solid var(--line)}
.b.ok{background:#e3f4e6;color:#1b5e2a;border-color:#bfe2c5}.b.warn{background:#eef0f3;color:#44515f}.b.review{background:#fde8e4;color:#8a2412;border-color:#f3c2b9}
ol{list-style:none;padding:0;margin:0;columns:2;gap:12px}ol li{padding:6px 0;border-bottom:1px solid var(--line);break-inside:avoid}
ol li span{display:inline-block;width:24px;color:var(--acc);font-weight:700}ol li em{float:right;color:var(--mut);font-style:normal;font-size:12px;margin-right:8px}
.kwbox h3{font-size:15px;margin:16px 0 6px}.kwbox ol{columns:1}.empty{color:var(--mut)}.foot{margin-top:32px;color:var(--mut);font-size:12px}
.nav{display:flex;justify-content:space-between;margin-top:20px;font-size:14px}.nav a{color:var(--acc)}
@media(max-width:640px){.grid{grid-template-columns:1fr}.card{grid-template-columns:24px 1fr auto}.thumb{display:none}ol{columns:1}}
"""

def page(title, body, script=""):
    banner = '<div class="banner"><b>샘플 데이터입니다.</b> 실제 영상이 아니며, API 키 연결 전 화면·로직 검증용입니다.</div>' if SAMPLE else ""
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><style>{CSS}</style></head><body><main>{banner}{body}</main><script>{script}</script></body></html>')

def analyze(videos, now):
    default_prev = now - timedelta(hours=24)
    rows, dropped = [], Counter()
    for v in videos:
        if not is_short_by_duration(v["duration"], cfg["short_max_seconds"]):
            dropped["길이 3분 초과"] += 1; continue
        hit = None
        for p in cfg["people"]:
            st, alias = match_person(v, p)
            if st: hit = (p, st, alias); break
        if not hit:
            dropped["대상 인물 아님/제외어"] += 1; continue
        p, st, alias = hit
        pt = v.get("prev_collected_at")
        prev_time = datetime.fromisoformat(pt.replace("Z", "+00:00")) if pt else default_prev
        score, mode = surge_score(v["views"], v.get("prev_views"), v["published_at"], now, prev_time)
        rows.append(dict(v, pid=p["id"], person=p["name"], status=st, alias=alias,
                         score=score, mode=mode, shorts=v.get("is_shorts_page", True)))
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows, dropped

def card(r, rank, now):
    badge, cls = ("쇼츠 확인됨", "ok") if r["shorts"] else ("3분 이하 영상", "warn")
    rev = '<span class="b review">확인 필요</span>' if r["status"] == "review" else ""
    delta = f'+{fmt_num(r["views"] - r["prev_views"])}' if r.get("prev_views") is not None else "신규"
    hue = sum(map(ord, r["id"])) * 37 % 360
    url = (f'https://www.youtube.com/shorts/{r["id"]}' if r["shorts"] else f'https://www.youtube.com/watch?v={r["id"]}')
    link = f'href="{url}" target="_blank" rel="noopener noreferrer"'
    return (f'<article class="card{"" if r["shorts"] else " noshorts"}"><div class="rank">{rank}</div>'
            f'<a class="thumb" {link} style="background:hsl({hue} 40% 85%)">▶</a><div class="info">'
            f'<h3 class="v"><a {link}>{e(r["title"])}</a></h3><p class="meta">{e(r["channel_title"])} · {int(hours_since(r["published_at"], now))}시간 전 · '
            f'조회수 {fmt_num(r["views"])} ({delta})</p><p><span class="b {cls}">{badge}</span>'
            f'<span class="b">별칭: {e(r["alias"])}</span>{rev}</p></div>'
            f'<div class="score"><b>{fmt_num(r["score"])}</b><small>회/시간<br>{"증가량" if r["mode"]=="delta" else "평균(첫날)"}</small></div></article>')

TOGGLE = ("const c=document.getElementById('only');function f(){document.querySelectorAll('.card.noshorts')"
          ".forEach(x=>x.style.display=c.checked?'none':'')}if(c){c.onchange=f;f();}")

STOP = set("shorts 쇼츠 영상 하이라이트 레전드 풀버전 비하인드 근황 일상".split())

def keywords(mine, n=10):
    words = Counter()
    for r in mine:
        for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", r["title"] + " " + " ".join(r.get("tags", []))):
            if w.lower() not in STOP: words[w] += 1
    return words.most_common(n)

def kw_list(items):
    return "".join(f'<li><span>{i+1}</span>{e(w)}<em>{c}</em></li>' for i, (w, c) in enumerate(items))

def report_page(person, date, rows, dropped, now, prev_date, next_date):
    mine = [r for r in rows if r["pid"] == person["id"]]
    shown = mine[:cfg["top_n"]]
    pn = (f'<a href="{person["id"]}_{prev_date}.html">← {prev_date}</a>' if prev_date else "<span></span>")
    nn = (f'<a href="{person["id"]}_{next_date}.html">{next_date} →</a>' if next_date else "<span></span>")
    body = (f'<div class="crumb"><a href="index.html">메인</a> › <a href="{person["id"]}.html">{e(person["name"])}</a> › {date}</div>'
            f'<h1>{e(person["name"])} · {date} 리포트</h1>'
            f'<div class="sub">한국 · 쇼츠 {cfg["short_max_seconds"]}초 이하 · 수집 {now.astimezone(KST).strftime("%H:%M")} KST</div>'
            f'<div class="bar"><label><input type="checkbox" id="only" checked> 쇼츠 확인된 영상만 보기</label></div>'
            f'<h2>급등 Top {cfg["top_n"]}</h2>' +
            ("".join(card(r, i + 1, now) for i, r in enumerate(shown)) or '<p class="empty">이 날짜에 해당 영상이 없습니다.</p>') +
            f'<div class="nav">{pn}{nn}</div>'
            f'<p class="foot">전체 수집분 중 제외: {" · ".join(f"{k} {v}건" for k, v in dropped.items()) or "없음"}<br>'
            f'급등 점수 = 시간당 조회수 증가량(전일 스냅샷 대비). 스냅샷이 없는 첫날은 업로드 후 평균 시간당 조회수로 대체.</p>')
    return page(f'{person["name"]} {date}', body, TOGGLE), mine

def main():
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.html"): f.unlink()
    today = datetime.now(timezone.utc)
    if SAMPLE:
        days = {(today - timedelta(days=i)).astimezone(KST).strftime("%Y-%m-%d"): (today - timedelta(days=i), make_sample(today - timedelta(days=i), i)) for i in range(3)}
    else:
        days = {}
        for f in sorted((ROOT / "data").glob("20*.json")):
            vs = json.loads(f.read_text(encoding="utf-8"))
            ts = vs[0].get("collected_at") if vs else None
            days[f.stem] = (datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else datetime.fromisoformat(f.stem + "T12:00:00+09:00"), vs)
    dates = sorted(days, reverse=True)           # 최신순
    summary = {p["id"]: [] for p in cfg["people"]}
    for date in dates:
        now, videos = days[date]
        rows, dropped = analyze(videos, now)
        i = dates.index(date)
        prev_d = dates[i + 1] if i + 1 < len(dates) else None   # 더 과거
        next_d = dates[i - 1] if i > 0 else None                # 더 최근
        for p in cfg["people"]:
            html_, mine = report_page(p, date, rows, dropped, now, prev_d, next_d)
            (OUT / f'{p["id"]}_{date}.html').write_text(html_, encoding="utf-8")
            summary[p["id"]].append((date, len(mine), mine[0] if mine else None, keywords(mine)))
    # 키워드 페이지 (2단): 일별 목록
    for p in cfg["people"]:
        items = "".join(
            f'<a class="day" href="{p["id"]}_{d}.html"><div><b>{d}</b><div class="d2">'
            + (f'영상 {n}건 · 1위: {e(top["title"][:32])}' if top else '해당 영상 없음') +
            '</div></div><span class="arrow">리포트 보기 →</span></a>' for d, n, top, _kw in summary[p["id"]])
        al = ", ".join(p["aliases"] + p["ambiguous_aliases"])
        body = (f'<div class="crumb"><a href="index.html">메인</a> › {e(p["name"])}</div><h1>{e(p["name"])}</h1>'
                f'<div class="sub">검색어: {e(al)}</div><h2>일별 리포트</h2>{items}')
        (OUT / f'{p["id"]}.html').write_text(page(p["name"], body), encoding="utf-8")
    # 메인 (1단): 키워드 3개
    cards = ""
    for p in cfg["people"]:
        d, n, top, kws = summary[p["id"]][0]
        cards += (f'<div class="kwbox"><a class="kw" href="{p["id"]}.html"><h2>{e(p["name"])}</h2><div class="n">최근 리포트 {d} · 영상 {n}건</div>'
                  f'<div class="t">{("🔥 " + e(top["title"][:34])) if top else "해당 영상 없음"}</div><div class="go">일별 리포트 보기 →</div></a>'
                  f'<h3>연관 검색어 <span class="sub">Top 10</span></h3>'
                  + (f'<ol>{kw_list(kws)}</ol>' if kws else '<p class="empty">키워드 없음</p>') + '</div>')
    body = (f'<h1>숏폼 트렌드 모니터</h1><div class="sub">한국 · 쇼츠 {cfg["short_max_seconds"]}초 이하 · 매일 1회 업데이트</div>'
            f'<div class="grid">{cards}</div>')
    (OUT / "index.html").write_text(page("숏폼 트렌드 모니터", body), encoding="utf-8")
    print("built:", sorted(x.name for x in OUT.glob("*.html")))

main()
