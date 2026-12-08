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
:root{color-scheme:light dark;--bg:#fff;--fg:#151b30;--mut:#5b6580;--card:#f2f5fb;--line:#dde3ef;--acc:#2f4fd8;
--rev-bg:#fde9e6;--rev-fg:#8a2412;--wide-bg:#e4e9f4;--wide-fg:#37425e;--ban-bg:#fff4d6;--ban-fg:#5c4400;--ban-line:#ecd48a}
@media(prefers-color-scheme:dark){:root{--bg:#0e1118;--fg:#e9ecf5;--mut:#9aa4ba;--card:#171b26;--line:#272d3b;--acc:#8fa3ff;
--rev-bg:#3a1c15;--rev-fg:#ffb9a8;--wide-bg:#232938;--wide-fg:#b4bfd6;--ban-bg:#33290c;--ban-fg:#f1dd9a;--ban-line:#5c4a14}}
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
.kwbox h3{font-size:.875rem;margin:18px 0 0}.kwbox h3+.n{margin:0 0 4px;font-size:.75rem}
.lead+.lead{border-top:0}.note{margin:-8px 0 12px}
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
/* 메인: 인물 카드와 인기 차트가 데스크톱 한 화면에 들어오도록 압축 */
main.wide{max-width:1180px;padding:14px 16px 32px}
.wide h1{font-size:1.375rem;display:inline-block;margin:0 12px 0 0}.wide h1+.sub{display:inline-block}
.wide .grid{margin-top:8px;gap:12px}.wide .kwbox{padding:10px 12px 8px}
.wide .kwbox h2{display:inline;font-size:1rem}.wide .kwbox>.n{display:inline;margin-left:8px;font-size:.75rem}
.wide .lead{grid-template-columns:27px minmax(0,1fr);gap:8px;padding:5px 0}.wide .kwbox>.n+.lead{margin-top:6px}
.wide .lead .thumb{width:27px;height:48px;border-radius:4px}
.wide .lt{margin:0;line-height:1.3}.wide .lv{font-size:.8125rem;line-height:1.35;-webkit-line-clamp:2}
.wide .kwbox h3{display:inline-block;margin:6px 6px 0 0;font-size:.8125rem}.wide .kwbox h3+.n{display:inline;font-size:.6875rem}
.wide ol{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(5,auto);grid-auto-flow:column;column-gap:14px}
.wide ol li{padding:1px 0;font-size:.75rem;line-height:1.5;gap:6px;border:0}
.wide .go{margin-top:4px;font-size:.75rem}
.wide .grid+section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:12px;align-items:start}
.wide .grid+section h2,.wide .grid+section .note{grid-column:1/-1}
.wide .grid+section h2{margin:12px 0 0;font-size:1rem}.wide .note{margin:0 0 6px;font-size:.75rem}
.wide .card{grid-template-columns:1.25rem 27px minmax(0,1fr) auto;gap:8px;padding:4px 10px;margin-bottom:4px;border-radius:8px}
.wide .card .thumb{width:27px;height:48px;border-radius:4px;grid-row:auto}.wide .card .rank{font-size:.875rem;grid-row:auto}
.wide h3.v{font-size:.8125rem;-webkit-line-clamp:1}.wide .meta{margin:1px 0 0;font-size:.6875rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wide .card .score{grid-column:auto;display:block;text-align:right}.wide .card .score b{font-size:.875rem}.wide .card .score small{display:none}
.cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-items:start}
.cols h2{margin:10px 0 0;font-size:1rem}.cols .note{margin:0 0 6px}
.wide .crumb{margin-bottom:4px}.wide .bar{margin-top:4px}.wide .nav{margin-top:8px;font-size:.8125rem}.wide .foot{margin-top:8px}
.cols .card{padding:2px 10px;margin-bottom:3px;line-height:1.4}.cols .card .thumb{width:24px;height:42px}
.cols .flags{margin:0;line-height:1}.cols .b{font-size:.6875rem;line-height:1.2;padding:0 6px}
.wide .bar{display:inline-flex;margin:0 0 0 12px;vertical-align:middle}
.wide .nav{margin-top:2px}.wide .foot{margin-top:2px;line-height:1.4}.wide:has(.cols){padding-bottom:10px}
@media(max-width:760px){.cols{grid-template-columns:minmax(0,1fr)}.grid{grid-template-columns:1fr}.wide .grid+section{grid-template-columns:minmax(0,1fr)}}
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
            f'<div class="score"><b>{fmt_num(r["score"])}</b><small>회/시간 · {"최근 증가" if r["mode"]=="delta" else "업로드 후 평균"}</small></div></article>')

TOGGLE = ("const c=document.getElementById('only');function f(){document.querySelectorAll('.card.noshorts')"
          ".forEach(x=>x.style.display=c.checked?'none':'')}if(c){c.onchange=f;f();}")

STOP = set("shorts 쇼츠 영상 하이라이트 레전드 풀버전 비하인드 근황 일상 예능 예능레전드 이유 유머 웃긴영상".split())

def keywords(mine, person, n=10):
    """뜨는 소재 Top n: (단어, 그 단어가 나온 영상 수). 본인 이름·그룹명은 빼고, 쪼개지는 작품명은 합친다."""
    names = sorted(person.get("keyword_exclude", []), key=len, reverse=True)
    name_re = re.compile("|".join(map(re.escape, names)), re.I) if names else None
    words = Counter()
    for r in mine:
        text = r["title"] + " " + " ".join(r.get("tags", []))
        found = set()
        for label, variants in person.get("keyword_phrases", {}).items():
            pat = re.compile("|".join(map(re.escape, variants)), re.I)
            if pat.search(text):
                found.add(label); text = pat.sub(" ", text)
        if name_re: text = name_re.sub(" ", text)
        found.update(w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", text) if w.lower() not in STOP)
        words.update(sorted(found))
    return words.most_common(n)

def split_rank(mine):
    """(계속 오르는 영상, 새로 잡힌 영상). 두 점수는 기준이 달라 한 순위로 섞지 않는다."""
    return ([r for r in mine if r["mode"] == "delta" and r["score"] > 0],
            [r for r in mine if r["mode"] == "vph"])

def ranking(title, note, rows, empty, now):
    body = "".join(card(r, i + 1, now) for i, r in enumerate(rows[:cfg["top_n"]])) or f'<p class="empty">{empty}</p>'
    return f'<section><h2>{title} Top {cfg["top_n"]}</h2><p class="sub note">{note}</p>{body}</section>'

def kw_list(items):
    return "".join(f'<li><span>{i+1}</span>{e(w)}<em>{c}</em></li>' for i, (w, c) in enumerate(items))

def report_page(person, date, rows, dropped, now, prev_date, next_date):
    mine = [r for r in rows if r["pid"] == person["id"]]
    rising, fresh = split_rank(mine)
    pn = (f'<a href="{person["id"]}_{prev_date}.html">← {prev_date}</a>' if prev_date else "<span></span>")
    nn = (f'<a href="{person["id"]}_{next_date}.html">{next_date} →</a>' if next_date else "<span></span>")
    body = (f'<div class="crumb"><a href="index.html">메인</a> › <a href="{person["id"]}.html">{e(person["name"])}</a> › {date}</div>'
            f'<h1>{e(person["name"])} · {date} 리포트</h1>'
            f'<div class="sub">한국 · 쇼츠 {cfg["short_max_seconds"]}초 이하 · 수집 {now.astimezone(KST).strftime("%H:%M")} KST</div>'
            f'<div class="bar"><label><input type="checkbox" id="only" checked> 쇼츠 확인된 영상만 보기</label></div>'
            + '<div class="cols">' + ranking("계속 오르는 영상", "직전 수집 때도 있던 영상 · 그 뒤 늘어난 조회수 기준", rising,
                      "비교할 직전 수집분이 없거나 조회수가 늘어난 영상이 없습니다.", now)
            + ranking("새로 잡힌 영상", "이번에 처음 수집된 영상 · 업로드 후 평균 속도 기준", fresh,
                      "새로 잡힌 영상이 없습니다.", now) + '</div>' +
            f'<div class="nav">{pn}{nn}</div>'
            f'<p class="foot">전체 수집분 중 제외: {" · ".join(f"{k} {v}건" for k, v in dropped.items()) or "없음"}<br>'
            f'오른쪽 숫자는 시간당 조회수입니다. 두 순위는 계산 기준이 달라 점수를 서로 비교하지 않습니다.</p>')
    return page(f'{person["name"]} {date}', body, TOGGLE, wide=True), mine

TREND_TITLE = "전체 뜨는 예능 쇼츠"

def build_trend():
    """data/trend 스냅샷으로 일별 페이지를 만들고, 메인에 넣을 최신 섹션 HTML을 돌려준다."""
    files = sorted((ROOT / "data" / "trend").glob("20*.json"), reverse=True)
    dates = [f.stem for f in files]
    section = ""
    for i, f in enumerate(files):
        vs = json.loads(f.read_text(encoding="utf-8"))
        if not vs: continue
        now = datetime.fromisoformat(vs[0]["collected_at"].replace("Z", "+00:00"))
        rows = []
        for v in vs:
            if not v.get("is_shorts_page"): continue
            pt = v.get("prev_collected_at")
            score, mode = surge_score(v["views"], v.get("prev_views"), v["published_at"], now,
                                      datetime.fromisoformat(pt.replace("Z", "+00:00")) if pt else None)
            rows.append(dict(v, status="match", score=score, mode=mode, shorts=True))
        rows.sort(key=lambda r: r["score"], reverse=True)
        rising, fresh = split_rank(rows)
        d = f.stem
        pn = f'<a href="trend_{dates[i+1]}.html">← {dates[i+1]}</a>' if i + 1 < len(dates) else "<span></span>"
        nn = f'<a href="trend_{dates[i-1]}.html">{dates[i-1]} →</a>' if i > 0 else "<span></span>"
        body = (f'<div class="crumb"><a href="index.html">메인</a> › {d}</div><h1>{TREND_TITLE} · {d}</h1>'
                f'<div class="sub">YouTube 한국 엔터테인먼트 인기 차트 중 쇼츠 · 오른쪽 숫자는 시간당 조회수 · 수집 {now.astimezone(KST).strftime("%H:%M")} KST</div>'
                + '<div class="cols">' + ranking("계속 오르는 영상", "직전 수집 때도 차트에 있던 영상 · 그 뒤 늘어난 조회수 기준", rising,
                          "비교할 직전 수집분이 없거나 겹치는 영상이 없습니다.", now)
                + ranking("새로 잡힌 영상", "이번에 처음 수집된 영상 · 업로드 후 평균 속도 기준", fresh,
                          "새로 잡힌 영상이 없습니다.", now) + '</div>'
                + f'<div class="nav">{pn}{nn}</div>')
        (OUT / f"trend_{d}.html").write_text(page(f"{TREND_TITLE} {d}", body, wide=True), encoding="utf-8")
        if i == 0:
            top, note = ((rising, "직전 수집 이후 조회수가 가장 빠르게 늘어난 순") if rising
                         else (fresh, "업로드 후 평균 조회 속도가 빠른 순"))
            section = (ranking(TREND_TITLE, f"{d} · YouTube 한국 엔터테인먼트 인기 차트 · {note} · 오른쪽 숫자는 시간당 조회수", top, "해당 영상 없음", now)
                       + f'<a class="go" href="trend_{d}.html">전체 순위 보기 →</a>')
    return section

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
            leads = [(label, next((r for r in group if r["shorts"]), None))
                     for label, group in zip(("계속 오르는 1위", "새로 잡힌 1위"), split_rank(mine))]
            summary[p["id"]].append((date, len(mine), [x for x in leads if x[1]], keywords(mine, p)))
    # 키워드 페이지 (2단): 일별 목록
    for p in cfg["people"]:
        items = "".join(
            f'<a class="day" href="{p["id"]}_{d}.html"><div><b>{d}</b><div class="d2">'
            + (f'영상 {n}건 · {top[0][0]}: {e(top[0][1]["title"][:32])}' if top else '해당 영상 없음') +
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
        for label, r in top:
            _u, th = thumb(r, link=False)
            lead += (f'<a class="lead" href="{p["id"]}_{d}.html">{th}'
                     f'<span><span class="lt">{label}</span><span class="lv">{e(r["title"])}</span></span></a>')
        lead = lead or '<p class="empty">해당 영상 없음</p>'
        cards += (f'<section class="kwbox"><h2><a href="{p["id"]}.html">{e(p["name"])}</a></h2><p class="n">최근 리포트 {d} · 영상 {n}건</p>{lead}'
                  f'<h3>뜨는 소재 Top 10</h3><p class="n">제목·태그에 나온 영상 수</p>'
                  + (f'<ol>{kw_list(kws)}</ol>' if kws else '<p class="empty">키워드 없음</p>') +
                  f'<a class="go" href="{p["id"]}_{d}.html">{d} 리포트 보기 →</a></section>')
    body = (f'<h1>숏폼 트렌드 모니터</h1><div class="sub">한국 · 쇼츠 {cfg["short_max_seconds"]}초 이하 · 매일 1회 업데이트</div>'
            f'<div class="grid">{cards}</div>{build_trend()}')
    (OUT / "index.html").write_text(page("숏폼 트렌드 모니터", body, wide=True), encoding="utf-8")
    print("built:", sorted(x.name for x in OUT.glob("*.html")))

main()
