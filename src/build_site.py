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
:root{color-scheme:light dark;--bg:#f5f4ef;--fg:#1b1a17;--mut:#5d5b54;--card:#fff;--line:#e2e0d8;--acc:#b82a14;
--rev-bg:#fbe9e5;--rev-fg:#8a2412;--wide-bg:#ebeef1;--wide-fg:#3f4b57;--ban-bg:#fff4d6;--ban-fg:#5c4400;--ban-line:#ecd48a}
@media(prefers-color-scheme:dark){:root{--bg:#141413;--fg:#efeee9;--mut:#a6a49d;--card:#1d1d1b;--line:#302f2c;--acc:#ff7a5c;
--rev-bg:#3a1c15;--rev-fg:#ffb9a8;--wide-bg:#26292d;--wide-fg:#b9c3cd;--ban-bg:#33290c;--ban-fg:#f1dd9a;--ban-line:#5c4a14}}
*{box-sizing:border-box}
body{margin:0;font:15px/1.55 "Pretendard Variable",Pretendard,system-ui,-apple-system,"Segoe UI","Malgun Gothic","Noto Sans KR",sans-serif;
background:var(--bg);color:var(--fg);-webkit-font-smoothing:antialiased;scrollbar-color:var(--line) transparent}
::selection{background:var(--acc);color:var(--bg)}
a{color:inherit;text-decoration:none}
a:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px;border-radius:4px}
main{max-width:760px;margin:0 auto;padding:28px 16px 72px}main.wide{max-width:1080px}
h1,h2,h3{text-wrap:balance;font-feature-settings:"tnum"}
h1{margin:0 0 6px;font-size:1.75rem;line-height:1.25;letter-spacing:-.02em}
h2{font-size:1.125rem;margin:32px 0 12px;letter-spacing:-.01em}
.sub{color:var(--mut);font-size:.8125rem}
.crumb{font-size:.8125rem;color:var(--mut);margin-bottom:18px}.crumb a{text-decoration:underline;text-underline-offset:3px}
.banner{background:var(--ban-bg);color:var(--ban-fg);border:1px solid var(--ban-line);border-radius:8px;padding:10px 12px;margin:0 0 16px;font-size:.8125rem}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-top:24px}
.kwbox{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 18px 14px}
.kwbox h2{margin:0;font-size:1.25rem}.kwbox h2 a:hover{color:var(--acc)}
.kwbox .n{margin:2px 0 14px;font-size:.8125rem;color:var(--mut)}
.lead{display:grid;grid-template-columns:54px minmax(0,1fr);gap:12px;align-items:center;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.lead:hover .lv{color:var(--acc)}.lt{display:block;font-size:.75rem;color:var(--acc);font-weight:700;margin-bottom:2px}
.lv{font-size:.875rem;line-height:1.4;font-weight:600;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;transition:color .15s}
.kwbox h3{font-size:.875rem;margin:18px 0 4px}
.go{display:inline-block;margin-top:14px;color:var(--acc);font-size:.8125rem;font-weight:700;text-underline-offset:3px}.go:hover{text-decoration:underline}
ol{list-style:none;padding:0;margin:0;font-variant-numeric:tabular-nums}
ol li{display:flex;gap:10px;align-items:baseline;padding:6px 0;border-bottom:1px solid var(--line);font-size:.875rem}
ol li:last-child{border-bottom:0}ol li span{width:1.4em;color:var(--mut);font-size:.75rem}ol li:nth-child(-n+3) span{color:var(--acc);font-weight:700}
ol li em{margin-left:auto;color:var(--mut);font-style:normal;font-size:.75rem}
.day{display:flex;justify-content:space-between;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:8px;transition:border-color .15s}
.day:hover{border-color:var(--acc)}.day b{font-size:1rem;font-variant-numeric:tabular-nums}.day .d2{font-size:.8125rem;color:var(--mut)}.day .arrow{color:var(--acc);font-size:.8125rem;font-weight:700;white-space:nowrap}
.bar{display:flex;gap:12px;align-items:center;margin:16px 0 0}label{font-size:.8125rem;cursor:pointer}input[type=checkbox]{accent-color:var(--acc)}
.card{display:grid;grid-template-columns:2rem 54px minmax(0,1fr) auto;gap:14px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:8px;transition:border-color .15s}
.card:hover{border-color:var(--acc)}
.thumb{display:block;width:54px;height:96px;border-radius:6px;overflow:hidden;background:var(--line)}.thumb img{display:block;width:100%;height:100%;object-fit:cover}
.rank{font-weight:700;color:var(--mut);text-align:center;font-size:1.0625rem;font-variant-numeric:tabular-nums}.card:nth-of-type(-n+3) .rank{color:var(--acc)}
h3.v{margin:0;font-size:.9375rem;line-height:1.4;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
h3.v a:hover{text-decoration:underline;text-underline-offset:3px;color:var(--acc)}
.meta{margin:3px 0 0;font-size:.8125rem;color:var(--mut)}.flags{margin:6px 0 0}
.score{text-align:right;font-variant-numeric:tabular-nums}.score b{display:block;font-size:1.25rem;line-height:1.2}.score small{color:var(--mut);font-size:.75rem}
.b{display:inline-block;font-size:.75rem;padding:1px 8px;border-radius:99px;margin-right:6px}
.b.review{background:var(--rev-bg);color:var(--rev-fg)}.b.warn{background:var(--wide-bg);color:var(--wide-fg)}
.empty{color:var(--mut)}.foot{margin-top:36px;color:var(--mut);font-size:.75rem;line-height:1.6}
.nav{display:flex;justify-content:space-between;margin-top:24px;font-size:.875rem}.nav a{color:var(--acc);font-weight:600}
@media(max-width:900px){.grid{grid-template-columns:1fr}}
@media(max-width:640px){.card{grid-template-columns:1.5rem 48px minmax(0,1fr);gap:10px}.card .thumb{width:48px;height:86px;grid-row:1/3}
.card .rank{grid-row:1/3}.card .score{grid-column:3;text-align:left;display:flex;gap:6px;align-items:baseline}.card .score b{font-size:1rem}}
"""

def page(title, body, script="", wide=False):
    banner = '<div class="banner"><b>샘플 데이터입니다.</b> 실제 영상이 아니며, API 키 연결 전 화면·로직 검증용입니다.</div>' if SAMPLE else ""
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><style>{CSS}</style></head><body><main{' class="wide"' if wide else ''}>{banner}{body}</main><script>{script}</script></body></html>')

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

def thumb(r, link=True):
    url = (f'https://www.youtube.com/shorts/{r["id"]}' if r["shorts"] else f'https://www.youtube.com/watch?v={r["id"]}')
    img = f'https://i.ytimg.com/vi/{r["id"]}/mqdefault.jpg'
    inner = f'<img src="{img}" alt="" loading="lazy" width="54" height="96" referrerpolicy="no-referrer">'
    if not link: return url, f'<span class="thumb">{inner}</span>'
    return url, (f'<a class="thumb" href="{url}" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">{inner}</a>')

def card(r, rank, now):
    url, th = thumb(r)
    link = f'href="{url}" target="_blank" rel="noopener noreferrer"'
    delta = f'+{fmt_num(r["views"] - r["prev_views"])}' if r.get("prev_views") is not None else "신규"
    flags = ""
    if r["status"] == "review": flags += f'<span class="b review">확인 필요 · 매칭 {e(r["alias"])}</span>'
    if not r["shorts"]: flags += '<span class="b warn">가로 영상 (3분 이하)</span>'
    flags = f'<p class="flags">{flags}</p>' if flags else ""
    return (f'<article class="card{"" if r["shorts"] else " noshorts"}"><div class="rank">{rank}</div>{th}<div class="info">'
            f'<h3 class="v"><a {link}>{e(r["title"])}</a></h3><p class="meta">{e(r["channel_title"])} · {int(hours_since(r["published_at"], now))}시간 전 · '
            f'조회수 {fmt_num(r["views"])} ({delta})</p>{flags}</div>'
            f'<div class="score"><b>{fmt_num(r["score"])}</b><small>회/시간 · {"증가량" if r["mode"]=="delta" else "평균(첫날)"}</small></div></article>')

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
        lead = ""
        if top:
            _u, th = thumb(top, link=False)
            lead = (f'<a class="lead" href="{p["id"]}_{d}.html">{th}'
                    f'<span><span class="lt">급등 1위</span><span class="lv">{e(top["title"])}</span></span></a>')
        else:
            lead = '<p class="empty">해당 영상 없음</p>'
        cards += (f'<section class="kwbox"><h2><a href="{p["id"]}.html">{e(p["name"])}</a></h2><p class="n">최근 리포트 {d} · 영상 {n}건</p>{lead}'
                  f'<h3>연관 검색어 Top 10</h3>'
                  + (f'<ol>{kw_list(kws)}</ol>' if kws else '<p class="empty">키워드 없음</p>') +
                  f'<a class="go" href="{p["id"]}_{d}.html">{d} 리포트 보기 →</a></section>')
    body = (f'<h1>숏폼 트렌드 모니터</h1><div class="sub">한국 · 쇼츠 {cfg["short_max_seconds"]}초 이하 · 매일 1회 업데이트</div>'
            f'<div class="grid">{cards}</div>')
    (OUT / "index.html").write_text(page("숏폼 트렌드 모니터", body, wide=True), encoding="utf-8")
    print("built:", sorted(x.name for x in OUT.glob("*.html")))

main()
