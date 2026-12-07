"""Build week10/report.html (Korean) from output files, SPEC.md, ERRORS.md and verify.sh output.

Every number in the text is read from a file at build time; commentary that interprets the
numbers sits in COMMENT and was written after checking the output files.
"""
import base64
import html
import re
import subprocess
from pathlib import Path

import pandas as pd

WK = Path(__file__).resolve().parents[1]
ROOT = WK.parent
OUT = WK / "output"
TPL = ROOT / ".claude/skills/weekly-repro/report_template.html"
STYLE = re.search(r"<style>.*?</style>", TPL.read_text(encoding="utf-8"), re.S).group(0)
E = html.escape

# ---------------------------------------------------------------- inputs
spec = (WK / "SPEC.md").read_text(encoding="utf-8")
res = pd.read_csv(OUT / "results.csv").set_index("id")
det = pd.read_csv(OUT / "results_detail.csv")
ds = pd.read_csv(OUT / "data_summary.csv").set_index("item")["value"]
chk_mask = pd.read_csv(OUT / "chk_mask_frac.csv").set_index("item")["value"]
seeds = pd.read_csv(OUT / "pyro_seeds.csv")
sv = pd.read_csv(OUT / "scvitools" / "summary.csv")
CHK = {p.stem: pd.read_csv(p) for p in OUT.glob("chk_*.csv")}
targets = []
sec = ""
for line in spec.splitlines():
    if line.startswith("## "):
        sec = line
    elif "Targets" in sec and line.startswith("|") and not line.startswith("| id") and not line.startswith("|--"):
        f = [c.strip() for c in line.strip("|").split("|")]
        targets.append(dict(id=f[0], source=f[1], paper=f[2], tol=f[3], type=f[4]))
targets = pd.DataFrame(targets)
reqs = re.findall(r"^- \[([ xX])\] (.+)$", spec.split("## Requirements")[1].split("## ")[0], re.M)
mism = spec.split("## Mismatch notes")[1].strip().splitlines()
err_rows = [l for l in (ROOT / "ERRORS.md").read_text(encoding="utf-8").splitlines()
            if l.startswith("| week10")]
vr = subprocess.run([r"C:\Program Files\Git\bin\bash.exe", "scripts/verify.sh", "week10"], cwd=ROOT,
                    capture_output=True, text=True, encoding="utf-8")
vlines = [l for l in vr.stdout.splitlines() if re.match(r"^(PASS|FAIL|EXPLAINED)", l)]
verdict = [l for l in vr.stdout.splitlines() if l.startswith("VERDICT")][0]
vsum = [l for l in vr.stdout.splitlines() if l.startswith("== summary")][0]


def m(impl, metric, stat="mean"):
    r = det[(det.impl == impl) & (det.metric == metric)]
    return float(r[stat].iloc[0])


def img(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def fig(path, cap):
    return f'<figure><img src="{img(path)}" alt="{E(cap)}"><figcaption>{cap}</figcaption></figure>'


def table(df, cls=None):
    h = "".join(f"<th>{E(str(c))}</th>" for c in df.columns)
    body = []
    for _, r in df.iterrows():
        cells = []
        for c in df.columns:
            v = r[c]
            k = (cls or {}).get((r.name, c), "")
            cells.append(f'<td class="{k}">{v if isinstance(v, str) and v.startswith("<") else E(str(v))}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def f4(x):
    return f"{x:.4f}"


def f2(x):
    return f"{x:.2f}"


# ---------------------------------------------------------------- numbers used in text
V = {k: float(res.loc[k, "value"]) for k in res.index}
REPO = {r.id: float(r.paper) for r in targets.itertuples() if r.paper not in ("-", "")}
rel = lambda k: (V[k] - REPO[k]) / REPO[k] * 100  # noqa: E731
COMMENT = {}  # filled below after the results were checked
exec((WK / "code" / "report_comment.py").read_text(encoding="utf-8"))  # defines COMMENT from V, REPO, det

# ---------------------------------------------------------------- sections
S = []
status = {}
for l in vlines:
    kind = l.split()[0]
    mm = re.match(r"^\w+\s+(?:req.*|file.*|([\w]+):)", l)
    if mm and mm.group(1):
        status[mm.group(1)] = kind
n_pass = sum(l.startswith("PASS") for l in vlines)
n_exp = sum(l.startswith("EXPLAINED") for l in vlines)
n_fail = sum(l.startswith("FAIL") for l in vlines)

cards = [
    ("검증 결과 (verify.sh)", verdict.replace("VERDICT: ", ""), f"PASS {n_pass} · 설명된 불일치 {n_exp} · FAIL {n_fail}"),
    ("Test NLL (낮을수록 좋음)", f2(V["test_nll"]), f"repo {f2(REPO['test_nll'])} · 차이 {rel('test_nll'):+.2f}%"),
    ("Imputation 중앙 L1", f"{V['imp_l1']:.3f}", f"repo {REPO['imp_l1']:.3f} · 차이 {rel('imp_l1'):+.1f}%"),
    ("K=7 NMI / ARI", f"{V['nmi_k7']:.3f} / {V['ari_k7']:.3f}", f"repo {REPO['nmi_k7']:.3f} / {REPO['ari_k7']:.3f}"),
]
S.append('<div class="cards">' + "".join(
    f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="s">{s}</div></div>'
    for k, v, s in cards) + "</div>")

toc = [("glossary", "용어"), ("s1", "한눈에 보기"), ("s2", "논문 요약"), ("s3", "분석 과정"), ("s4", "분석 설정"),
       ("s5", "데이터"), ("s6", "학습 손실·수렴"), ("s7", "잠재공간"), ("s8", "재구성 성능"), ("s9", "추가 분석"),
       ("s10", "교차검증"), ("s11", "불일치 원인"), ("s12", "과제 수행 범위"), ("s13", "프롬프트·오케스트레이션"),
       ("s14", "AI 오류·코드 수정 내역"), ("s15", "팀원 비교·한계")]
S.append('<nav class="toc">' + "".join(f'<a href="#{i}">{t}</a>' for i, t in toc) + "</nav>")

GL = [
    ("scVI", "single-cell Variational Inference. 단일세포 RNA 계수 행렬을 잠재변수 z(세포 상태, 10차원)와 ℓ(라이브러리 크기, 세포별 포착·시퀀싱 깊이)로 설명하는 심층 생성모형. 이 논문(Lopez 2018)이 제안."),
    ("CORTEX", "Zeisel 등(2015)의 생쥐 대뇌피질 세포 3,005개 자료. 연구자가 붙인 7개 세포형 라벨이 있어 잠재공간이 세포형을 잘 나누는지 평가하는 데 쓰인다."),
    ("ZINB", "Zero-inflated negative binomial. 음이항(과분산 계수)에 '기술적 0'(dropout)을 섞은 분포. scVI의 관측모형 p(x|z,ℓ)."),
    ("라이브러리 크기 ℓ", "세포당 총 분자 수의 척도 인자. scVI는 log ℓ에 학습 세트의 log 총계수 평균·분산을 쓴 정규 사전분포를 둔다."),
    ("ELBO / −ELBO", "log p(x)의 변분 하한. 이 보고서의 'test NLL'은 test 세포당 −ELBO 평균(낮을수록 좋음)으로, 저자 repo의 정의를 따른다."),
    ("KL warmup", "학습 초기에 KL(q(z|x)‖p(z)) 항의 가중치를 0에서 서서히 올리는 기법. repo는 가중치 = min(1, epoch/400)이라 250 epoch 학습에서는 최대 0.62에 그친다."),
    ("amortised 추론 / test-time 최적화", "amortised: encoder 하나가 모든 세포의 q(z|x)를 한 번에 낸다. test-time 최적화: 학습이 끝난 뒤 decoder는 고정하고 test 세포에 대해 encoder만 더 최적화해 −ELBO를 낮춘다. repo는 ZINB-WaVE와 공정 비교하려고 후자를 썼다(scVI.py:500-506)."),
    ("Imputation 중앙 L1", "학습 행렬의 비영(非零) 원소 10%를 0으로 지운 뒤 모델이 복원한 평균(px_rate = ℓ·ρ)과 원래 값의 절대오차 중앙값."),
    ("Silhouette / NMI / ARI", "Silhouette: 실제 라벨 기준으로 같은 세포형끼리 가깝고 다른 세포형과 먼 정도(−1~1). NMI·ARI: 잠재공간 K-means(K=7, 초기값 200회) 군집과 실제 라벨의 일치도(0~1, 1이 완전 일치)."),
    ("t-SNE", "고차원 점들의 이웃 관계를 2차원에 보존하는 시각화. 축 자체에는 의미가 없다."),
    ("Pyro model / guide / SVI", "model: 생성 과정을 pyro.sample 문으로 선언(z, log ℓ, x). guide: 변분분포 q(z,ℓ|x)를 선언. SVI: guide를 model의 사후분포에 맞추도록 ELBO를 확률적 경사로 최대화하는 Pyro의 학습기."),
    ("poutine.scale / TraceMeanField_ELBO", "poutine.scale: 특정 sample site의 로그확률에 가중치를 곱하는 Pyro 효과 처리기(여기선 KL warmup과 미니배치 평균에 사용). TraceMeanField_ELBO: 가능한 KL 항을 해석적으로 계산하는 ELBO 추정기(논문 p.9의 '해석적 KL'과 일치)."),
    ("scvi-tools", "scVI의 현재 공식 PyTorch 구현(v1.5.2). 이번 주 교차검증용 두 번째 패키지."),
    ("author repo", "input/author_repo. 저자의 원 TensorFlow 1.3/Python 2.7 재현 코드와 노트북. 이 환경에서는 실행할 수 없어 저장된 출력값을 기준값(목표)으로 썼다."),
    ("weekly-repro 스킬", "매주 재현 과제의 절차서(Triage → SPEC → 구조 선택 → 구현 → 검증 → 보고서 → 회고). 이 보고서도 그 절차의 6단계 산출물."),
    ("doc-explorer 에이전트", "큰 문서를 대신 읽고 요청한 사실만 요약해 돌려주는 하위 에이전트(구조 C). 이번 주에는 repo 노트북(0.8–1.2 MB)에서 설정과 저장된 수치를 뽑았다."),
    ("SPEC.md / results.csv / verify.sh", "SPEC.md: 요구사항·분석 선택·목표값과 허용오차(실행 전에 고정). results.csv: 코드가 쓴 우리 값(id,value,cause). verify.sh: 둘을 비교해 항목별 PASS/FAIL/EXPLAINED(허용오차 밖이지만 원인 기록됨)를 출력."),
    ("ERRORS.md / DECISIONS.md / STATE.md", "AI가 틀린 사례 기록 / 구조·허용오차 등 결정 기록 / 현재 단계와 다음 행동(재개용)."),
]
S.append('<h2 id="glossary">읽기 전에: 용어</h2><dl class="gl">' + "".join(
    f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in GL) + "</dl>")

S.append(f'<h2 id="s1">1. 한눈에 보기</h2>{COMMENT["s1"]}')

S.append("""<h2 id="s2">2. 논문 요약</h2>
<p>단일세포 RNA-seq 자료는 세포마다 포착 효율과 시퀀싱 깊이가 달라 0이 많고 잡음이 크다. Lopez 등(2018, <i>Nature Methods</i>)은
이를 확률적 생성모형으로 다루는 <b>scVI</b>를 제안했다. 각 세포의 유전자 발현 x는 잠재 상태 z(10차원 정규)와 라이브러리 크기 ℓ(로그정규)에서
신경망 decoder가 만든 ZINB 분포로부터 생성된다고 가정하고, encoder 신경망으로 사후분포 q(z,ℓ|x)를 근사하는 변분추론(ELBO 최대화)과
미니배치 확률적 최적화(Adam, ε=0.01, 배치 128)로 학습한다(p.8–10).</p>
<p>논문은 이 하나의 모형을 정규화·배치 보정·시각화·군집·차등발현 등 여러 과제에 쓰고, 모형 적합도를 (1) 지운 값을 복원하는 imputation 오차,
(2) 학습에 쓰지 않은 세포의 로그가능도(held-out likelihood), (3) 잠재공간 군집 점수로 평가했다(p.4–5, p.14–15).
CORTEX(3,005세포, 분산 상위 558유전자, 7세포형)는 이 세 평가가 모두 있는 기준 자료다(p.12). 이번 과제는 이 scVI를 <b>Pyro</b>로 간단히 다시 짜서
학습 손실·잠재표현·재구성 성능을 기준 구현과 대조하는 것이다. 논문의 CORTEX 수치는 보충자료(본 PDF에 없음)에 있으므로, 목표값은 저자 repo 노트북에 저장된 출력에서 가져왔다.</p>""")

PROC = [
    ("Triage: 공지·논문·repo 파악", "Opus 5.5 (메인)", "input/notice.png, 논문 p.1,3–5,8–15",
     "PDF 렌더러가 없어 PyMuPDF로 페이지별 텍스트 추출 후 읽음"),
    ("repo 설정·저장 수치 추출 (구조 C)", "doc-explorer 하위 에이전트", "author_repo/*.ipynb, scVI.py, helper.py",
     "분할 seed, 16 step/epoch, warmup, 목표값(1196.37, 2.452, K=7 군집 점수) 회수"),
    ("핵심 코드 직접 확인", "Opus 5.5 (메인)", "helper.py:20-93, scVI.py:468-512, benchmarking.py",
     "test NLL이 'test-time encoder 최적화 후 −ELBO'임을 발견 → 실행 전에 primary 절차로 SPEC에 고정"),
    ("SPEC·PLAN 작성, 허용오차 고정", "Opus 5.5 (메인)", "SPEC.md, PLAN.md, DECISIONS.md", "모든 목표·허용오차를 학습 전에 기록"),
    ("전처리", "01_data.py", "output/cortex.npz, data_summary.csv",
     f"세포·유전자·train 수 일치, 손상 비율 {ds['mask_frac']:.6f} vs repo 0.070871 → chk_mask_frac.py로 원인 점검"),
    ("Pyro scVI 구현·스모크 테스트", "scvi_pyro.py, 02_train.py", "code/",
     "초안 오류 2건(분산 초기값, 경로 타입) 발견·수정 → ERRORS.md"),
    ("학습 5 seed 병렬 + scvi-tools 3 seed", "02_train.py, xv_scvitools.py", "output/pyro/, output/scvitools/",
     COMMENT["proc_train"]),
    ("집계·그림·verify", "90_results.py, verify.sh", "results.csv, fig_*.png", f"{vsum.replace('== summary: ', '')} → {verdict}"),
    ("불일치 원인 점검", "chk_*.py", "output/chk_*.csv", COMMENT["proc_chk"]),
    ("보고서·회고", "95_report.py", "report.html, RETRO.md", "모든 수치를 출력 파일에서 읽어 생성"),
]
S.append('<h2 id="s3">3. 분석 과정</h2><ol class="proc">' + "".join(
    f'<li><div class="box"><b>{E(t)}</b><br><span class="who">{E(w)}</span>'
    f'<span class="files">{E(fl)}</span><span class="ev">{E(ev)}</span></div></li>' for t, w, fl, ev in PROC)
    + "</ol><p class='note'>팀원 흐름: 팀원 브랜치(origin/doyun, origin/SeongHun)에 10주차 결과가 없어 비교 흐름도는 생략.</p>")

setting = pd.DataFrame([
    ("자료", "CORTEX 3,005세포, std 상위 558유전자", "동일", "동일(같은 cortex.npz)"),
    ("분할", "train_test_split(random_state=0), 2,253/752", "동일", "동일"),
    ("신경망", "은닉 1층×128, ReLU+BN, encoder 입력 dropout 0.1, z 10차원", "동일(Dropout→Linear→BN→ReLU)", "Linear→BN→ReLU→Dropout (패키지 고정)"),
    ("가중치 초기화", "truncated normal sd 0.01, θ: N(0,1)", "동일", "PyTorch 기본값"),
    ("최적화", "Adam lr 4e-4, ε 0.01, 배치 128", "동일", "동일, weight decay 0"),
    ("epoch 정의", "16 step, 복원추출 (250 epoch = 4,000 step)", "동일", "전체 셔플 1회 = 18 step (4,500 step)"),
    ("KL warmup", "min(1, epoch/400), KL_z에만", "동일 (epoch 0은 1e-8)", "n_epochs_kl_warmup=400"),
    ("test NLL", "test-time encoder 최적화 1000 epoch 후 −ELBO", "동일", "amortised −ELBO만 (get_elbo)"),
    ("Imputation", "비영 10% 삭제, 새 모델 200 epoch, 샘플 px_rate", "동일", "동일 (get_normalized_expression, latent 라이브러리)"),
    ("군집", "샘플 z, KMeans(7, n_init=200)", "동일 + seed 고정", "동일"),
    ("반복", "1회", "seed 0–4 평균", "seed 0–2 평균"),
], columns=["항목", "repo (TF, 기준)", "우리 (Pyro)", "scvi-tools (교차검증)"])
S.append(f'<h2 id="s4">4. 분석 설정</h2>{table(setting)}<p class="note">팀원: 10주차 결과 없음.</p>')

data_t = pd.DataFrame([
    ("세포 수", f"{int(ds['n_cells'])}", "3005"), ("유전자 수 (선택 후)", f"{int(ds['n_genes'])}", "558"),
    ("train / test", f"{int(ds['n_train'])} / {int(ds['n_test'])}", "2253 / 752"),
    ("train 비영 원소 수", f"{int(ds['nnz_train'])}", "890,970–890,979 (손상 비율에서 역산)"),
    ("손상 비율 (mask_frac)", f"{ds['mask_frac']:.6f}", "0.070871"),
] + [(f"세포형: {c}", f"{int(ds['n_' + c])}", "") for c in
     ["astrocytes_ependymal", "endothelial-mural", "interneurons", "microglia", "oligodendrocytes", "pyramidal CA1", "pyramidal SS"]],
    columns=["항목", "우리", "repo"])
S.append(f'<h2 id="s5">5. 데이터</h2>{table(data_t)}{COMMENT["s5"]}')

S.append(f'<h2 id="s6">6. 결과: 학습 손실과 수렴</h2>{fig(OUT / "fig_loss.png", "왼쪽: 학습 손실(미니배치 −ELBO, KL_z는 warmup 가중). 가운데: Pyro test −ELBO(amortised, kl=1). 오른쪽: test-time encoder 최적화 동안 test −ELBO.")}'
         f'{fig(OUT / "repo_img" / "repo_training_curve.png", "repo CORTEX-scVI.ipynb cell-11에 저장된 TF 학습 곡선(원본 이미지 그대로).")}{COMMENT["s6"]}')

S.append(f'<h2 id="s7">7. 결과: 잠재공간</h2>{fig(OUT / "fig_latent.png", "Pyro 잠재 z(seed 0, train 2,253세포). 왼쪽 t-SNE, 오른쪽 repo와 같은 세포형 순서로 정렬한 거리행렬.")}'
         f'{fig(OUT / "repo_img" / "repo_latent_distance.png", "repo cell-37의 TF 잠재공간 거리행렬(원본 이미지).")}{COMMENT["s7"]}')

S.append(f'<h2 id="s8">8. 결과: 재구성 성능</h2>{fig(OUT / "fig_recon.png", "held-out NLL, imputation 중앙 L1, K=7 군집 점수: repo vs Pyro vs scvi-tools (오차막대 = seed 간 SD).")}'
         f'{fig(OUT / "repo_img" / "repo_imputation.png", "repo cell-33의 TF imputation 밀도도(원본 이미지).")}{COMMENT["s8"]}')

S.append(f'<h2 id="s9">9. 추가 분석</h2>{COMMENT["s9"]}')
S.append(f'<h2 id="s10">10. 교차검증 (scvi-tools)</h2>{COMMENT["s10"]}')
S.append(f'<h2 id="s11">11. 목표값 대비 판정과 불일치 원인</h2>{COMMENT["s11"]}')
req_t = pd.DataFrame([("충족" if c.strip() else "미충족", r) for c, r in reqs], columns=["상태", "요구사항 (SPEC.md)"])
S.append(f'<h2 id="s12">12. 과제 공지 수행 범위</h2>{table(req_t)}')
S.append(f'<h2 id="s13">13. 프롬프트·오케스트레이션 구조와 결과</h2>{COMMENT["s13"]}')
err_df = pd.DataFrame([[c.strip() for c in r.strip("|").split("|")] for r in err_rows],
                      columns=["주차", "무엇이 틀렸나", "어떻게 발견", "어떻게 수정", "결과 영향"])
S.append(f'<h2 id="s14">14. AI 오류 사례와 AI 코드 수정 내역</h2>{COMMENT["s14"]}{table(err_df)}')
S.append(f'<h2 id="s15">15. 팀원 비교와 한계</h2>{COMMENT["s15"]}')

page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>10주차 scVI 재현</title>{STYLE}</head>
<body><main><header><h1>10주차: Pyro로 만든 간단한 scVI와 변분추론</h1>
<p>Lopez et al. (2018) <i>Deep generative modeling for single-cell transcriptomics</i>, Nature Methods 15:1053 · 자료: CORTEX</p>
<p>기준 구현 = 저자 repo(TensorFlow) 저장 출력 · 교차검증 = scvi-tools 1.5.2 · 생성: code/95_report.py</p></header>
{''.join(S)}</main></body></html>"""
(WK / "report.html").write_text(page, encoding="utf-8")
print("report.html written,", len(page) // 1024, "KB;", verdict, vsum)
