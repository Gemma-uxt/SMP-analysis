"""메일로 보낼 '파일 하나짜리' HTML 만들기.

사이트용 HTML(docs/*.html)은 그래프 프로그램(Chart.js)·로고·3장 시간별 데이터를 바깥 파일에서 불러온다.
여기서는 그것들을 모두 파일 안에 넣어, 인터넷이나 사이트 접속 없이 파일 하나만 열어도 다 보이게 한다.
글꼴(Noto Sans KR)은 인터넷이 되면 받아 쓰고, 안 되면 맑은 고딕으로 보인다.
"""
import base64
import json
import re
import sys
from pathlib import Path

DOCS = Path("docs")
OUT = DOCS / "download"
CHART = Path("scripts/vendor/chart.umd.min.js")
CDN = '<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>'
FETCH = "fetch('data/hourly_est.json?'+Date.now())"


def standalone(src: Path, dst: Path):
    h = src.read_text(encoding="utf-8")
    # 1) 그래프 프로그램을 파일 안에
    if CDN not in h:
        raise SystemExit(f"{src}: Chart.js 불러오는 줄을 못 찾음")
    h = h.replace(CDN, "<script>\n" + CHART.read_text(encoding="utf-8") + "\n</script>", 1)
    # 2) 로고를 파일 안에
    logo = "data:image/png;base64," + base64.b64encode((DOCS / "img/logo.png").read_bytes()).decode()
    h = h.replace('src="img/logo.png"', f'src="{logo}"')
    # 3) 3장 시간별 데이터를 파일 안에 (사이트에서 불러오던 것을 값으로)
    if FETCH in h:
        data = json.dumps(json.loads((DOCS / "data/hourly_est.json").read_text(encoding="utf-8")),
                          ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        h = h.replace(FETCH, f"Promise.resolve({{ok:true,json:()=>Promise.resolve({data})}})", 1)
    # 4) 남은 바깥 의존 확인 (글꼴 제외)
    left = [x for x in re.findall(r'(?:src|href)="([^"#][^"]*)"', h)
            if not x.startswith(("data:", "https://fonts.", "javascript:"))]
    left += re.findall(r"fetch\(", h)
    if left:
        raise SystemExit(f"{src}: 아직 바깥 파일에 기대는 곳 {left}")
    OUT.mkdir(parents=True, exist_ok=True)
    dst.write_text(h, encoding="utf-8")
    return dst


def main(months):
    out = []
    for m in months:
        out.append(standalone(DOCS / f"{m}.html", OUT / f"smp-report-{m}.html"))
    out.append(standalone(DOCS / "solar-scenario.html", OUT / "solar-scenario.html"))
    for p in out:
        print(p, f"{p.stat().st_size / 1e6:.1f}MB")


if __name__ == "__main__":
    main(sys.argv[1:] or [json.loads((DOCS / "data/reports.json").read_text(encoding="utf-8"))[-1]["m"]])
