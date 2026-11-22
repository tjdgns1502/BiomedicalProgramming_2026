"""95_report.py - build week08/report.html (Korean, self-contained) from output files, SPEC.md, ERRORS.md, PLAN.md."""
import base64
import csv
import html
import re
from pathlib import Path

W = Path(__file__).resolve().parents[1]
ROOT = W.parent
TPL = ROOT / ".claude/skills/weekly-repro/report_template.html"
e = html.escape


def kv(p):
    return {r["id"]: float(r["value"]) for r in csv.DictReader(open(W / p))}


c = kv("output/c_main.csv")
xv = kv("output/xv_main.csv")
res = {r["id"]: r for r in csv.DictReader(open(W / "output/results.csv"))}
sw = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(W / "output/sweep.csv"))]
data = list(csv.DictReader(open(W / "data/example.csv")))
spec = (W / "SPEC.md").read_text(encoding="utf-8")
plan_first = (W / "PLAN.md").read_text(encoding="utf-8").splitlines()[0]


def section(name):
    return spec.split(f"## {name}", 1)[1].split("\n## ", 1)[0]


targets = []
for line in section("Targets").splitlines():
    cells = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(cells) == 5 and re.match(r"^[a-z][a-z0-9_]*$", cells[0]) and cells[0] != "id":
        targets.append(dict(zip(["id", "source", "ref", "tol", "type"], cells)))


def status(t):
    ours = float(res[t["id"]]["value"])
    ref = float(res[t["source"][3:]]["value"]) if t["source"].startswith("xv:") else float(t["ref"])
    d = ours - ref
    ok = abs(d) <= float(t["tol"]) + 1e-12 * max(1, abs(ref))
    return ref, ours, d, "PASS" if ok else ("EXPLAINED" if res[t["id"]]["cause"] else "FAIL")


rows_t = [(t, *status(t)) for t in targets]
npass = sum(1 for r in rows_t if r[4] == "PASS")
nexp = sum(1 for r in rows_t if r[4] == "EXPLAINED")
ref_rows = [r for r in rows_t if r[0]["source"].startswith("R ")]
maxdiff = max(abs(r[3]) for r in ref_rows)
xv_rows = [r for r in rows_t if r[0]["source"].startswith("xv:")]
xv_max = max(abs(r[3]) for r in xv_rows)
reqs = re.findall(r"^- \[([ xX])\] (.+)$", section("Requirements"), re.M)
errs = [l for l in (ROOT / "ERRORS.md").read_text(encoding="utf-8").splitlines() if l.startswith("| week08 ")]

# tail sweep facts
p_cross = next((r["s"] for r in sw if r["ratio_p"] > 0.05), None)
dmin = min(sw, key=lambda r: r["diff"]); dmax = max(sw, key=lambda r: r["diff"])
pmin = min(sw, key=lambda r: r["diff_p"]); pmax = max(sw, key=lambda r: r["diff_p"])
rpmin = min(sw, key=lambda r: r["ratio_p"])
mono_d = all(a["diff"] >= b["diff"] for a, b in zip(sw, sw[1:]))
mono_p = all(a["diff_p"] <= b["diff_p"] for a, b in zip(sw, sw[1:]))
n_ev = {a: sum(1 for r in data if r["arm"] == a and r["event"] == "1") for a in ("0", "1")}


def f(x, k=2):
    return f"{x:.{k}f}"


def fp(p):
    return f"{p:.4f}" if p >= 0.0001 else f"{p:.2e}"


def img(name, alt):
    b = base64.b64encode((W / "output" / name).read_bytes()).decode()
    return f'<figure><img src="data:image/png;base64,{b}" alt="{e(alt)}"><figcaption>{e(alt)}</figcaption></figure>'


def table(head, rows, num_from=1):
    h = "".join(f'<th class="{"num" if i >= num_from else ""}">{e(x)}</th>' for i, x in enumerate(head))
    b = "".join("<tr>" + "".join(f'<td class="{"num" if i >= num_from else ""}">{x}</td>' for i, x in enumerate(r))
                + "</tr>" for r in rows)
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def pill(s):
    return f'<span class="pill {s.lower()}">{s}</span>'


parts = []
A = parts.append
A('<h1>8주차 재현 보고서: 꼬리가 갈라지는 생존곡선의 RMST 민감도 분석</h1>')
A('<p class="sub">Ueno &amp; Morita (2023), <i>Therapeutic Innovation &amp; Regulatory Science</i> 57:467-471 · '
  '구현 언어 C · 기준 R 패키지 rmstcompsens 0.1.5 · 교차검증 Python</p>')

A('<h2 id="summary">요약</h2><div class="cards">')
for lab, val, note in [
    ("R 기준값 대비 목표", f"{npass}/{len(rows_t)} PASS", f"EXPLAINED {nexp}, C와 R의 최대 절대차 {maxdiff:.1e}"),
    ("τ=24 RMST 차이 (Method 1)", f(c["diff_m1"]), f"95% CI {f(c['diff_m1_lo'])}~{f(c['diff_m1_hi'])}, p={fp(c['diff_m1_p'])}"),
    ("τ=24 RMST 차이 (Method 2)", f(c["diff_m2"]), f"95% CI {f(c['diff_m2_lo'])}~{f(c['diff_m2_hi'])}, p={fp(c['diff_m2_p'])}"),
    ("RMST 비 (Method 1)", f(c["ratio_m1"], 3), f"p={fp(c['ratio_m1_p'])}: 비 기준으로만 0.05 미만"),
    ("Python 교차검증", f"{len(xv_rows)}개 일치", f"C 대비 최대 절대차 {xv_max:.1e}"),
    ("AI 오류 기록", f"{len(errs)}건", "모두 분석 전에 발견, 결과 영향 없음"),
]:
    A(f'<div class="card"><div class="label">{e(lab)}</div><div class="value">{e(val)}</div><p class="note">{e(note)}</p></div>')
A('</div>')
A(f'<p class="note">C로 구현한 Kaplan-Meier·RMST·민감도 분석이 R 패키지 결과와 소수점 아래 6자리 기준 전부 일치했습니다 '
  f'(최대 차이 {maxdiff:.1e}). 꼬리 처리 가정에 따라 대조군 RMST는 {f(c["rmst0_m1"])}~{f(c["rmst0_m2"])}, '
  f'두 군 차이는 {f(c["diff_m2"])}~{f(c["diff_m1"])} 범위에서 움직였습니다.</p>')

A('<h2 id="glossary">용어 풀이</h2><dl class="gloss">')
for t, d in [
    ("우측 검열 (right censoring)", "관찰이 끝날 때까지 사건(사망·진행 등)이 일어나지 않은 환자. 사건 시점은 '그 이후'라는 것만 안다."),
    ("위험집합 (risk set)", "시점 t 직전까지 사건도 검열도 없어 아직 관찰 중인 환자 집합. 크기를 Y(t)로 쓴다."),
    ("Kaplan-Meier (KM) 곡선", "사건 시점마다 (1 - 사건 수/위험집합 크기)를 누적해 곱한 생존확률 계단 함수."),
    ("RMST", "제한평균생존시간. KM 곡선 아래 0~τ 면적 = τ까지 평균적으로 사건 없이 지낸 시간."),
    ("τ (tau)", "RMST를 계산하는 마감 시점. 이번 과제는 τ=24."),
    ("τ_srt / τ_lng", "짧은 쪽 곡선과 긴 쪽 곡선의 마지막 관찰 시점. 짧은 쪽이 검열로 끝나면 기존 방법은 τ를 τ_srt 이후로 잡을 수 없다."),
    ("Method 1 / Method 2", "τ_srt에서 검열된 환자를 τ_srt에서 사건으로 간주(1) 또는 τ까지 생존 후 τ에서 사건으로 간주(2)하는 두 극단 가정."),
    ("RMST 차이 / 비", "두 군 RMST의 뺄셈(시간 단위)과 나눗셈(배수). 비는 로그 척도에서 신뢰구간을 만든다."),
    ("표준오차·95% CI·p값", "추정치의 불확실성. 이번 분석은 정규근사: 추정치 ± 1.96×SE, 양측 p값."),
    ("위험비 (HR)·비례위험", "기존 표준 지표. 위험비가 시간에 따라 일정하다는 가정이 면역항암제처럼 꼬리가 갈라지는 경우 깨진다."),
    ("survRM2 / rmstcompsens", "R의 RMST 표준 패키지와 이 논문 저자의 민감도 분석 패키지(이번 주 기준 결과)."),
    ("weekly-repro 스킬", "주차별 재현 절차(설정→분류→SPEC→구현→검증→보고서→회고)를 정의한 작업 지침."),
    ("verify.sh", "SPEC의 목표값과 results.csv를 기계적으로 비교해 PASS/EXPLAINED/FAIL을 판정하는 스크립트."),
]:
    A(f"<dt>{e(t)}</dt><dd>{e(d)}</dd>")
A("</dl>")

A('<h2 id="paper">논문 요약</h2>')
A('<p>면역항암제 임상시험에서는 일부 환자가 오래 살아남아 생존곡선 꼬리가 군 간에 크게 벌어집니다. 이때 위험비는 비례위험 가정이 깨져 해석이 어렵고, '
  '대안인 RMST도 기존 소프트웨어(SAS, Stata, survRM2)에서는 짧은 곡선의 끝(τ_srt) 이후로 τ를 잡을 수 없습니다. '
  '짧은 곡선이 검열된 환자로 끝나면 그 뒤의 생존확률을 알 수 없기 때문입니다(p.469).</p>')
A('<p>저자들은 그 마지막 검열 환자에 대해 두 극단 가정을 세워 τ를 τ_lng까지 늘리는 민감도 분석을 제안합니다. Method 1은 τ_srt에서 사건이 일어났다고 보고, '
  'Method 2는 τ에서 사건이 일어났다고 봅니다. 그 사이 어느 시점을 가정하든 결과는 두 방법 사이에 놓이며, Method 1이 최대 차이·최소 p값, '
  'Method 2가 최소 차이·최대 p값을 준다고 주장합니다(p.469, 증명은 부록). 이 방법은 보조 분석일 뿐 주분석을 대신하지 않는다고 명시합니다.</p>')
A('<p>논문은 공개 곡선에서 복원한 두 사례를 제시합니다(Table 1, p.470). 복원 자료가 공개되지 않아 이 숫자들은 재현 대상이 아니며, 참고로만 싣습니다.</p>')
A(table(["사례", "방법 (τ)", "RMST 차이", "95% CI", "p"], [
    ["예시 1 (아테졸리주맙, TTD)", "기존 (18.7)", "1.71", "−0.05~3.47", "0.057"],
    ["", "Method 1 (28.7)", "4.72", "2.25~7.19", "0.0002"],
    ["", "Method 2 (28.7)", "2.51", "−0.58~5.60", "0.112"],
    ["예시 2 (니볼루맙+IPI, PFS)", "기존 (7.5)", "1.63", "0.61~2.65", "0.002"],
    ["", "Method 1 (13.8)", "4.19", "2.23~6.14", "0.00003"],
    ["", "Method 2 (13.8)", "3.81", "1.71~5.92", "0.0004"],
], num_from=2))

A('<h2 id="process">작업 과정</h2><ol class="flow">')
for title, badge, files, events in [
    ("설정 (Setup)", "주 에이전트 · Opus 5.5", "scripts/usage.sh week08 start, week08/{input,code,output,data}",
     [("err", "첫 실행 때 input/이 비어 있어 중단 → 사용자가 공지·논문을 넣은 뒤 같은 세션에서 재개")]),
    ("분류 (Triage)", "주 에이전트 · Opus 5.5", "input/과제 notice.png, 논문 pdftotext 230줄 1회 읽기",
     [("", "공지: C 구현, R 패키지 rmstcompsens 예제 자료, τ=24, R 결과와 비교")]),
    ("SPEC", "주 에이전트 · Opus 5.5", "SPEC.md (요구 9개, 목표 39개, xv 4개)",
     [("", "기준 = 논문이 아니라 R 패키지 출력(공지 지정). 논문 Table 1은 '재현 불가'로 분리"),
      ("", "논문 주장(Method 1 최대·Method 2 최소)을 claim_* 목표로 수치화")]),
    ("구조 결정", "주 에이전트 · Opus 5.5", f"PLAN.md: {plan_first}", [("", "자료 20명, 분석 1종 → 리뷰어·탐색 서브에이전트 불필요")]),
    ("구현", "주 에이전트 · Opus 5.5", "00_install.R, 01_reference.R, 02_rmst.c, 03_results.py, 04_figures.py",
     [("err", "AI 오류 2건(함수 이름 지어냄, 기준값 누락) → 스크립트 출력으로 발견해 수정, ERRORS.md 기록")]),
    ("검증", "주 에이전트 + Python 독립 구현", "xv_rmst.py, scripts/verify.sh week08",
     [("fix", f"첫 verify에서 목표 39개 모두 PASS, 남은 FAIL은 미작성 산출물뿐 → 산출물 작성 후 최종 PASS")]),
    ("보고서·회고", "주 에이전트 · Opus 5.5", "95_report.py → report.html, RETRO.md, usage.sh week08 end", []),
]:
    ev = "".join(f'<div class="event {k}">{e(t)}</div>' for k, t in events)
    A(f'<li><span class="title">{e(title)}</span><span class="badge">{e(badge)}</span>'
      f'<div class="files">{e(files)}</div>{ev}</li>')
A("</ol>")

A('<h2 id="data">설정과 자료</h2>')
A(f'<p>rmstcompsens 도움말 예제 자료: 치료군(arm 1) {sum(r["arm"]=="1" for r in data)}명 중 사건 {n_ev["1"]}건, '
  f'대조군(arm 0) {sum(r["arm"]=="0" for r in data)}명 중 사건 {n_ev["0"]}건. 대조군 마지막 관찰 τ_srt={c["tau_srt"]:g}(검열 {int(c["n_cens_at_tsrt"])}명), '
  f'치료군 마지막 관찰 τ_lng={c["tau_lng"]:g}, 평가 시점 τ=24.</p>')
A(table(["arm", "time", "event (1=사건, 0=검열)"], [[r["arm"], r["time"], r["event"]] for r in data]))
A('<p>분산은 survRM2 방식: 사건 시점 t_j마다 (t_j~τ 면적)² × d_j / (Y_j(Y_j−d_j))를 더하고, 위험집합이 모두 사건인 시점(Y_j=d_j)은 0으로 둡니다. '
  '동시각에는 사건을 검열보다 먼저 처리합니다(우리 가정, 표준 관례).</p>')

A('<h2 id="results">결과: R 기준 vs 우리(C) vs 팀원</h2>')
A(img("fig_km_area.png", "그림 1. 두 군 KM 곡선과 τ=24까지의 면적(RMST). 왼쪽 Method 1, 오른쪽 Method 2. 세로 눈금은 검열"))
rt = list(csv.DictReader(open(W / "output/rmst_table.csv")))
A('<h3>두 군 RMST 비교표 (우리 C 결과)</h3>')
A(table(["방법", "τ", "RMST arm 1 (SE)", "RMST arm 0 (SE)", "차이 [95% CI]", "p", "비 [95% CI]", "p"],
        [[r["method"], f"{float(r['tau']):g}", f"{f(float(r['rmst_arm1']))} ({f(float(r['se_arm1']))})",
          f"{f(float(r['rmst_arm0']))} ({f(float(r['se_arm0']))})",
          f"{f(float(r['diff']))} [{f(float(r['diff_lo']))}, {f(float(r['diff_hi']))}]", fp(float(r["diff_p"])),
          f"{f(float(r['ratio']),3)} [{f(float(r['ratio_lo']),3)}, {f(float(r['ratio_hi']),3)}]", fp(float(r["ratio_p"]))]
         for r in rt]))
A('<h3>목표별 비교 (R 기준값 vs C)</h3>')
A(table(["id", "출처", "R 기준", "우리 (C)", "차이", "허용", "판정"],
        [[e(t["id"]), e(t["source"]), f"{ref:.8f}", f"{ours:.8f}", f"{d:.1e}", e(t["tol"]), pill(s)]
         for t, ref, ours, d, s in rows_t if not t["id"].startswith(("xv_", "claim_"))], num_from=2))
A('<p><b>팀원:</b> git fetch 후 원격 브랜치 doyun, main에서 8주차 폴더(week08, 8th_*)를 찾았지만 없었습니다. 비교할 팀원 결과가 아직 없습니다.</p>')

A('<h2 id="extra">추가 분석: 꼬리 처리 가정에 따른 변화</h2>')
A(img("fig_tail_sweep.png", "그림 2. 검열 환자의 가정 사건 시점 s를 14.9에서 24까지 0.1 간격으로 바꿨을 때의 차이·비·p값"))
A(f'<p>s를 {sw[0]["s"]:g}에서 {sw[-1]["s"]:g}까지 {len(sw)}개 지점으로 바꾸면, RMST 차이는 '
  f'{"단조 감소" if mono_d else "비단조"}하여 최대 {f(dmax["diff"],4)}(s={dmax["s"]:g}), 최소 {f(dmin["diff"],4)}(s={dmin["s"]:g})이고, '
  f'차이의 p값은 {"단조 증가" if mono_p else "비단조"}하여 최소 {fp(pmin["diff_p"])}(s={pmin["s"]:g}), 최대 {fp(pmax["diff_p"])}(s={pmax["s"]:g})입니다. '
  f'논문 주장대로 Method 1(s=14.9)이 최대 차이·최소 p값, Method 2(s=24)가 최소 차이·최대 p값을 줍니다(claim_* 목표 4개 PASS).</p>')
A(f'<p class="note">RMST 비의 p값은 s={rpmin["s"]:g}에서 {fp(rpmin["ratio_p"])}로 0.05보다 작지만'
  + (f' s={p_cross:g}부터 0.05를 넘습니다.' if p_cross else '.')
  + f' 같은 Method 1에서도 차이의 p값은 {fp(c["diff_m1_p"])}입니다. 즉 "유의하다"는 결론이 대비(차이 vs 비)와 꼬리 가정 양쪽에 민감합니다. '
  f'n=20의 작은 예제라 신뢰구간이 넓습니다.</p>')
A(f'<p>기존 방법(τ=τ_srt={c["tau_srt"]:g})의 차이는 {f(c["conv_diff"])} (p={fp(c["conv_diff_p"])})로, τ를 24까지 늘린 민감도 분석보다 훨씬 작습니다. '
  f'치료군의 장기 생존 꼬리가 τ_srt 이후에 있어서입니다.</p>')

A('<h2 id="xv">교차검증</h2>')
A('<p>Python 표준 라이브러리만 쓴 독립 구현(xv_rmst.py)이 같은 data/example.csv를 읽어 계산했습니다. C와 구조가 다릅니다: KM을 함수로 만들어 구간별로 적분하고, '
  '각 사건 시점의 면적 A_j를 따로 적분하며, 정규분위수는 statistics.NormalDist를 씁니다. R 패키지 코드를 옮긴 것이 아닙니다.</p>')
A(table(["xv id", "비교 대상", "C 값", "Python 값", "차이", "판정"],
        [[e(t["id"]), e(t["source"][3:]), f"{ref:.12f}", f"{ours:.12f}", f"{d:.1e}", pill(s)] for t, ref, ours, d, s in xv_rows],
        num_from=2))

A('<h2 id="coverage">과제 요구사항 충족</h2>')
A(table(["상태", "요구사항 (SPEC.md)"], [[("✅" if x.strip() else "⬜"), e(t)] for x, t in reqs], num_from=9))

A('<h2 id="orchestration">프롬프트·오케스트레이션이 결과에 준 영향</h2><ul>')
for t in [
    "공지가 'R 기준 결과와 비교'라고 명시해 SPEC 기준을 논문 Table 1이 아닌 R 패키지 출력으로 잡았습니다. 그래서 목표 39개를 1e-6 수준의 엄격한 허용오차로 검증할 수 있었고, 복원 자료가 필요한 논문 숫자는 '재현 불가'로 분리했습니다.",
    "SPEC 단계에서 분산 공식(survRM2 방식, Y=d일 때 0)을 '우리 가정'으로 먼저 적었습니다. 그 결과 C 구현이 첫 실행에서 Method 1의 SE(위험집합 1명이 사건)까지 R과 일치했습니다.",
    "논문 주장 'Method 1이 최대 차이'를 claim_* 목표로 바꿔 놓은 덕분에, 꼬리 민감도 곡선이 그림에 그치지 않고 verify.sh가 판정하는 숫자가 되었습니다.",
    "Structure A(단일 에이전트)로 진행했습니다. 자료가 작고 기준 코드가 있어 plan-reviewer·doc-explorer를 부를 근거가 없었고, 서브에이전트 토큰을 쓰지 않았습니다.",
    "'스크립트는 요약만 출력' 규칙 때문에 R 패키지 소스(551줄)를 대화에 읽지 않고 파일로만 저장했습니다. 그 대신 C와 R이 일치하는지로 공식을 확인했습니다.",
    "첫 /goal 실행은 input/이 비어 있어 중단됐고, stop hook이 계속 재시도하다가 사용자가 자료를 넣은 뒤 같은 세션에서 이어졌습니다. 그 대기 동안의 토큰도 USAGE.md에 포함됩니다.",
]:
    A(f"<li>{e(t)}</li>")
A("</ul>")

A('<h2 id="errors">AI 오류</h2>')
A(table(["무엇이 틀렸나", "어떻게 발견", "어떻게 수정", "결과 영향"],
        [[e(x.strip()) for x in l.strip().strip("|").split("|")[1:5]] for l in errs], num_from=9))

A('<h2 id="limits">한계</h2><ul>')
for t in [
    "자료가 패키지 예제 20명뿐이라 신뢰구간이 넓고, 임상적 해석보다 구현 검증이 목적입니다.",
    "논문 Table 1의 실제 사례 숫자는 복원 자료가 공개되지 않아 재현하지 못했습니다.",
    "τ_srt에 검열된 환자가 1명이라, 여러 명일 때 p값을 최대·최소로 만드는 조합 탐색(패키지의 p value=max/min 출력)은 검증하지 않았습니다.",
    "분산·신뢰구간은 survRM2와 같은 정규근사입니다. 표본이 작을 때의 정확도는 따로 평가하지 않았습니다.",
    "팀원의 8주차 결과가 아직 원격에 없어 팀원 비교를 하지 못했습니다.",
]:
    A(f"<li>{e(t)}</li>")
A("</ul>")

tpl = TPL.read_text(encoding="utf-8")
out = tpl.replace("<title>weekNN 재현 보고서</title>", "<title>week08 재현 보고서</title>")
out = out.replace("<!-- filled by code/95_report.* -->", "\n".join(parts))
(W / "report.html").write_text(out, encoding="utf-8")

# phone-width static check
imgs = re.findall(r"<img [^>]*src=\"([^\"]{0,30})", out)
tables = len(re.findall(r"<table", out)); wrapped = len(re.findall(r'<div class="tw"><table', out))
wide = re.findall(r"width:\s*(\d{3,})px", out)
print(f"report.html {len(out)//1024} KB, images={len(imgs)} all_data_uri={all(s.startswith('data:') for s in imgs)}, "
      f"tables={tables} wrapped={wrapped}, fixed_widths>640={[w for w in wide if int(w) > 640]}, "
      f"external_src={bool(re.search(r'(src|href)=\"https?:', out))}")
print(f"targets PASS={npass} EXPLAINED={nexp} of {len(rows_t)}; requirements ticked={sum(1 for x,_ in reqs if x.strip())}/{len(reqs)}")
