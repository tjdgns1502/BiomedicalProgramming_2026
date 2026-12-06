# Commentary for report.html; exec'd inside 95_report.py (uses V, REPO, det, m, ds, seeds, sv, CHK, table, f2, f4).
# Written after reading the output files; every number below is read from them at build time.


def cv(name, item):
    return float(CHK[name].set_index("item").loc[item, "value"])


LT = "chk_long_training" in CHK
py_tt, py_am = m("pyro", "test_nll"), m("pyro", "test_elbo_amort")
py_is = -m("pyro", "test_marg_ll_is")
sv_am = m("scvitools", "test_elbo_amort")
fa_ours = -cv("chk_test_nll", "fa_heldout_score_ours")
n_tt_worse = int((seeds.test_nll > seeds.test_elbo_amort).sum())
COMMENT = {}

COMMENT["s1"] = f"""<ul>
<li><b>무엇을 했나</b>: scVI(변분 오토인코더 형태의 ZINB 생성모형)를 Pyro의 model/guide와 SVI로 직접 구현하고, 저자 repo의 CORTEX 노트북과 같은 전처리·하이퍼파라미터·평가 절차(분할 seed, 16 step/epoch, KL warmup, test-time encoder 최적화, 손상 방식)를 코드 단위로 맞춰 5개 seed로 학습했다. 같은 설정의 scvi-tools로 교차검증했다.</li>
<li><b>잠재표현·재구성 오차는 재현됨</b>: K=7 silhouette {f4(V['sil_k7'])} (repo {f4(REPO['sil_k7'])}), NMI {f4(V['nmi_k7'])} ({f4(REPO['nmi_k7'])}), ARI {f4(V['ari_k7'])} ({f4(REPO['ari_k7'])}), imputation 중앙 L1 {V['imp_l1']:.3f} ({REPO['imp_l1']:.3f}, {rel('imp_l1'):+.1f}%) 모두 실행 전에 정한 허용오차 안.</li>
<li><b>held-out NLL은 재현되지 않음</b>: 우리 {f2(V['test_nll'])} vs repo {f2(REPO['test_nll'])} ({rel('test_nll'):+.1f}%). 같은 데이터에서 독립 구현 scvi-tools도 amortised {f2(sv_am)}로 Pyro amortised {f2(py_am)}와 {(sv_am / py_am - 1) * 100:+.1f}% 차이뿐이고, 중요도 표집으로 추정한 −log p(x)도 {f2(py_is)} 수준이다. 우리 FA held-out 점수가 repo가 같은 분할에서 출력한 값과 소수 10자리까지 같으므로 데이터는 동일하며, 목표값 1196.37이 실린 repo 결과 노트북의 FA 값({cv('chk_test_nll', 'fa_nll_repo_results_nb'):.2f})은 이 데이터의 FA 값({f2(fa_ours)})과 달라 <b>목표값이 다른 실행에서 나온 것</b>으로 판단했다. 또 250 epoch는 이 자료에서 수렴 전이라, 같은 seed를 1,000 epoch 학습하면 {f2(cv('chk_long_training', 'test_nll_tt_e1000'))}({cv('chk_long_training', 'gap_to_repo_pct_e1000'):+.1f}%)까지 내려간다(11절).</li>
<li><b>판정</b>: verify.sh {verdict.replace('VERDICT: ', '')} — {vsum.replace('== summary: ', '')}. 허용오차 밖 2개(test_nll, mask_frac)는 원인을 기록한 EXPLAINED.</li></ul>"""

COMMENT["proc_train"] = (f"Pyro seed당 약 {seeds.total_time_s.mean() / 60:.0f}분(5개 병렬). scvi-tools 스크립트는 기록 키 오류·tensor 문자열 저장으로 2회 재실행")
COMMENT["proc_chk"] = ("FA held-out 점수가 repo와 10자리 일치 → 데이터 동일 확인, 목표 1196.37은 다른 실행 값으로 판단; "
                       "1000 epoch 학습으로 학습 부족 가설 점검")

COMMENT["s5"] = f"""<p>세포 수, 선택 유전자 수, train/test 크기, 7개 세포형별 세포 수가 repo와 모두 같다. 추가로 repo가 같은 분할에서 FA(인자분석, 10성분) held-out 점수로
출력한 −1304.09774005를 우리 행렬로 다시 계산하면 {cv('chk_test_nll', 'fa_heldout_score_ours'):.8f}로 같다(output/chk_test_nll.csv). FA는 train으로 적합하고 test로 점수를 내므로,
두 행렬이 repo와 사실상 동일하다는 강한 증거다.</p>
<p>유일하게 다른 값은 imputation용 손상 비율이다: 우리 {ds['mask_frac']:.6f} vs repo 0.070871. 비율 = ⌊0.1×비영 원소 수⌋/전체 원소 수이므로 repo의 손상 원본 행렬은
비영 원소가 {int(cv('chk_mask_frac', 'gap_to_repo'))}개 더 많다. 처음에는 경계 유전자 교체(558·559위 표준편차 차이 {cv('chk_mask_frac', 'sd_rel_gap_558_559') * 100:.2f}%)와 다른 세포 분할을
의심했지만, 위 FA 일치로 분할·유전자는 같음이 확인되어 <b>repo에 저장된 X_zero 파일이 지금의 data_train이 아닌 다른 행렬에서 만들어졌다</b>고 결론지었다.
손상 위치는 무작위이므로 imputation 비교에는 영향이 작다(같은 비율 10%를 지움).</p>"""

lt_txt = ""
if LT:
    g = cv("chk_long_training", "gap_to_repo_pct_e1000")
    e250, e1000 = cv("chk_long_training", "test_nll_tt_e250_same_seed"), cv("chk_long_training", "test_nll_tt_e1000")
    g250 = (e250 / REPO["test_nll"] - 1) * 100
    closed = (e250 - e1000) / (e250 - REPO["test_nll"]) * 100
    s0 = seeds.set_index("seed").loc[0]
    lt_txt = (f"<p><b>학습 길이(H2)</b>: seed 0을 1,000 epoch로 늘리면 amortised test −ELBO(1회 표본)가 epoch 250 {f2(cv('chk_long_training', 'test_nelbo_ep249'))}, "
              f"400 {f2(cv('chk_long_training', 'test_nelbo_ep399'))}, 750 {f2(cv('chk_long_training', 'test_nelbo_ep749'))}, 1000 {f2(cv('chk_long_training', 'test_nelbo_ep999'))}로 "
              f"출렁이며 내려가고, test-time 최적화 후 값은 {f2(e250)} → {f2(e1000)}가 된다. 목표와의 차이가 {g250:+.1f}% → {g:+.1f}%로 줄어 "
              f"<b>차이의 {closed:.0f}%가 학습 길이로 설명</b>되고, 남은 차이는 허용오차(2%) 밖이다. 반대로 같은 모델의 K=7 군집 점수는 "
              f"NMI {s0.nmi_k7:.3f} → {cv('chk_long_training', 'nmi_k7_e1000'):.3f}, ARI {s0.ari_k7:.3f} → {cv('chk_long_training', 'ari_k7_e1000'):.3f}, "
              f"silhouette {s0.sil_k7:.3f} → {cv('chk_long_training', 'sil_k7_e1000'):.3f}로 떨어졌다: 가능도와 잠재공간 군집성이 학습 길이에 따라 반대로 움직인다. "
              f"repo의 군집 점수(250 epoch 노트북)와 NLL 목표(다른 실행)가 서로 다른 학습 상태에서 나왔다면 둘을 한 설정으로 동시에 맞출 수 없다.</p>")

H = pd.concat([pd.read_csv(OUT / "pyro" / f"seed{s}_history.csv") for s in range(5)])
h_ep = H.groupby("epoch").train_loss.mean()
COMMENT["s6"] = f"""<p>Pyro와 repo 모두 첫 epoch의 손실이 수만 단위(Pyro 5 seed 평균 {h_ep.loc[0]:,.0f}, repo 그림 ≈ 37,000)에서 시작해
epoch 50에 {h_ep.loc[50]:,.0f}, epoch 100에 {h_ep.loc[100]:,.0f}까지 떨어지고 이후 천천히 감소한다. repo 이미지는 눈금이 커서 최종 수준(1,200대인지 1,400대인지)을 읽을 수 없다.
Pyro의 마지막 epoch 학습 손실(warmup 가중 KL)은 seed 평균 {m('pyro', 'final_train_loss'):.1f}, scvi-tools elbo_train(가중치 1)은 {m('scvitools', 'final_elbo_train'):.1f}이다.</p>
<p>250 epoch에서 KL 가중치는 0.62에 머물고 test −ELBO는 아직 내려가는 중이다(완전 수렴 전). repo도 같은 250 epoch 설정이다.
test-time encoder 최적화(오른쪽 그림)는 warmup이 0부터 다시 시작해 초반 −ELBO가 치솟았다가 내려오며, 최종값의 seed 간 흔들림이 크다:
5개 중 {n_tt_worse}개 seed에서는 최적화 후 값이 amortised 값보다 오히려 나빴다(lr 1e-3, ε 0.1, train 모드 BN의 잡음).</p>{lt_txt}"""

clu = pd.DataFrame([
    ("silhouette", f4(REPO["sil_k7"]), f"{m('pyro', 'sil_k7'):.4f} ± {m('pyro', 'sil_k7', 'sd'):.4f}", f"{m('scvitools', 'sil_k7'):.4f} ± {m('scvitools', 'sil_k7', 'sd'):.4f}"),
    ("NMI", f4(REPO["nmi_k7"]), f"{m('pyro', 'nmi_k7'):.4f} ± {m('pyro', 'nmi_k7', 'sd'):.4f}", f"{m('scvitools', 'nmi_k7'):.4f} ± {m('scvitools', 'nmi_k7', 'sd'):.4f}"),
    ("ARI", f4(REPO["ari_k7"]), f"{m('pyro', 'ari_k7'):.4f} ± {m('pyro', 'ari_k7', 'sd'):.4f}", f"{m('scvitools', 'ari_k7'):.4f} ± {m('scvitools', 'ari_k7', 'sd'):.4f}"),
], columns=["K=7 지표", "repo (TF, 1회)", "Pyro (평균 ± SD, 5 seed)", "scvi-tools (3 seed)"])
COMMENT["s7"] = f"""<p>t-SNE에서 7개 세포형이 대체로 분리되지만 endothelial-mural과 microglia는 한 덩어리로 섞이고, pyramidal SS 일부가 CA1·oligodendrocytes 쪽에 붙는다. 거리행렬은 repo 그림처럼 같은 세포형 블록이 대각선에 어둡게(가깝게) 모이며
뉴런 계열(interneurons, pyramidal SS/CA1)끼리, 비뉴런 계열끼리 더 가깝다(논문 p.5의 '계층 구조' 서술과 같은 방향).</p>{table(clu)}
<p>세 지표 모두 repo보다 조금 낮지만 실행 전 허용오차(silhouette·NMI ±0.05, ARI ±0.10) 안이다. repo 값은 seed 없는 KMeans 1회 결과이고, 우리 seed 간 SD가
{m('pyro', 'nmi_k7', 'sd'):.3f}(NMI)–{m('pyro', 'ari_k7', 'sd'):.3f}(ARI)이므로 repo 값은 우리 분포의 위쪽 끝(최대 NMI {m('pyro', 'nmi_k7', 'max'):.3f}, ARI {m('pyro', 'ari_k7', 'max'):.3f})에 해당한다.</p>"""

nll_t = pd.DataFrame([
    ("repo 결과 노트북 scVI (목표)", f2(REPO["test_nll"]), "test-time 최적화 후 −ELBO로 추정, 다른 실행"),
    ("repo 결과 노트북 ZINB-WaVE / FA", f"{1205.74:.2f} / {cv('chk_test_nll', 'fa_nll_repo_results_nb'):.2f}", "같은 그림의 비교 방법"),
    ("우리 데이터의 FA (repo prepro와 동일)", f2(fa_ours), "repo prepro 출력 1304.10과 10자리 일치"),
    ("Pyro: test-time 최적화 후 (primary)", f"{py_tt:.2f} ± {m('pyro', 'test_nll', 'sd'):.2f}", "repo cell-16 절차"),
    ("Pyro: amortised −ELBO", f"{py_am:.2f} ± {m('pyro', 'test_elbo_amort', 'sd'):.2f}", "encoder 그대로"),
    ("Pyro: 중요도 표집 −log p(x) (100표본)", f"{py_is:.2f}", "ELBO보다 촘촘한 추정"),
    ("scvi-tools: amortised −ELBO", f"{sv_am:.2f} ± {m('scvitools', 'test_elbo_amort', 'sd'):.2f}", "독립 구현"),
], columns=["held-out NLL (test 752세포, 세포당)", "값", "비고"])
imp_t = pd.DataFrame([
    ("repo 출력 (cell-31) / repo 결과 그림", f"{REPO['imp_l1']:.4f} / 2.325", ""),
    ("Pyro (샘플 px_rate 1회, primary)", f"{m('pyro', 'imp_l1'):.4f} ± {m('pyro', 'imp_l1', 'sd'):.4f}", f"repo 대비 {rel('imp_l1'):+.1f}%"),
    ("Pyro (px_rate 10회 평균)", f"{m('pyro', 'imp_l1_mean10'):.4f}", "추가 분석"),
    ("scvi-tools", f"{m('scvitools', 'imp_l1'):.4f} ± {m('scvitools', 'imp_l1', 'sd'):.4f}", "교차검증"),
], columns=["imputation 중앙 L1", "값", "비고"])
COMMENT["s8"] = f"{table(nll_t)}<p></p>{table(imp_t)}<p>imputation은 repo 두 값(2.452, 2.325) 사이 범위 근처로 재현된다. held-out NLL만 큰 차이가 나며 원인은 11절.</p>"

ext = pd.DataFrame([(f"K={k}", f"{m('pyro', f'sil_k{k}'):.3f}", f"{m('pyro', f'nmi_k{k}'):.3f}", f"{m('pyro', f'ari_k{k}'):.3f}",
                     {2: "0.328 / 0.767 / 0.851", 3: "0.294 / 0.693 / 0.774", 4: "0.329 / 0.695 / 0.676"}[k]) for k in (2, 3, 4)],
                   columns=["세포형 묶음", "Pyro silhouette", "Pyro NMI", "Pyro ARI", "repo sil / NMI / ARI"])
COMMENT["s9"] = f"""<ul>
<li><b>amortised vs test-time</b>: test-time encoder 최적화가 줄인 −ELBO는 seed 평균 {py_am - py_tt:+.1f} nats/세포에 그친다(목표와의 차이 {py_tt - REPO['test_nll']:.0f} nats에 비해 작다).</li>
<li><b>중요도 표집 log p(x)</b>: q를 제안분포로 한 100표본 추정(log p(x)의 더 촘촘한 하한, 즉 −log p(x)의 상한 추정)이 −log p(x) ≈ {py_is:.1f}로 amortised −ELBO보다 {py_am - py_is:.0f} nats만 낮다. encoder를 아무리 최적화해도 −ELBO는 −log p(x) 아래로 갈 수 없으므로, 같은 decoder로 1196.37에 닿을 가능성은 낮다. 목표에 닿으려면 생성모형(decoder) 자체가 더 잘 맞아야 하며, 이것이 학습 길이 점검(6절)으로 이어졌다.</li>
<li><b>z 평균 vs 표본</b>: 군집을 샘플 z 대신 사후평균으로 하면 K=7 NMI {m('pyro', 'nmi_k7_zmean'):.3f}, ARI {m('pyro', 'ari_k7_zmean'):.3f}, silhouette {m('pyro', 'sil_k7_zmean'):.3f}.</li>
<li><b>세포형 계층(K=2,3,4)</b>: repo가 같이 출력한 묶음 라벨로도 계산했다.</li></ul>{table(ext)}"""

xv_t = pd.DataFrame([
    ("test −ELBO (amortised)", f"{py_am:.2f}", f"{sv_am:.2f}", f"{(sv_am / py_am - 1) * 100:+.2f}%", "rel 0.02"),
    ("silhouette K=7", f"{m('pyro', 'sil_k7'):.4f}", f"{m('scvitools', 'sil_k7'):.4f}", f"{m('scvitools', 'sil_k7') - m('pyro', 'sil_k7'):+.4f}", "abs 0.05"),
    ("NMI K=7", f"{m('pyro', 'nmi_k7'):.4f}", f"{m('scvitools', 'nmi_k7'):.4f}", f"{m('scvitools', 'nmi_k7') - m('pyro', 'nmi_k7'):+.4f}", "abs 0.05"),
    ("ARI K=7 (참고)", f"{m('pyro', 'ari_k7'):.4f}", f"{m('scvitools', 'ari_k7'):.4f}", f"{m('scvitools', 'ari_k7') - m('pyro', 'ari_k7'):+.4f}", "-"),
    ("imputation L1 (참고)", f"{m('pyro', 'imp_l1'):.4f}", f"{m('scvitools', 'imp_l1'):.4f}", f"{m('scvitools', 'imp_l1') - m('pyro', 'imp_l1'):+.4f}", "-"),
], columns=["지표", "Pyro (5 seed)", "scvi-tools (3 seed)", "차이", "허용오차"])
COMMENT["s10"] = f"""<p>scvi-tools는 같은 모형을 다른 코드베이스(PyTorch Lightning, 다른 초기화·층 순서·epoch 정의)로 구현한 공식 패키지다.
같은 cortex.npz 분할과 하이퍼파라미터(lr 4e-4, ε 0.01, 배치 128, warmup 400 epoch, 잠재 라이브러리)로 학습했다.</p>{table(xv_t)}
<p>교차검증 3항목 모두 허용오차 안이다. 특히 독립 구현의 test −ELBO가 Pyro와 1% 안에서 같다는 것은 Pyro 구현이 '같은 모형을 같은 절차로' 학습했음을 뒷받침하고,
repo 목표 1196.37과의 차이가 우리 코드 오류보다는 목표값 쪽 문제임을 시사한다.</p>"""

vt = []
for l in vlines:
    mm = re.match(r"^(PASS|FAIL|EXPLAINED)\s+(\w+): (?:paper|primary\((\w+)\))=([^ ]+) ours=([^ ]+) diff=([^ ]+) tol=([^ ]+) \((\w+)", l)
    if mm:
        vt.append((mm.group(2), mm.group(4), mm.group(5)[:10], mm.group(6), f"{mm.group(8)} {mm.group(7)}", mm.group(1)))
vt = pd.DataFrame(vt, columns=["id", "기준값", "우리", "차이", "허용오차", "판정"])
cls = {(i, "판정"): {"PASS": "ok", "EXPLAINED": "warn", "FAIL": "bad"}[r] for i, r in vt["판정"].items()}
COMMENT["s11"] = f"""{table(vt, cls)}<p class="note">EXPLAINED = 허용오차 밖이지만 원인이 results.csv cause와 SPEC.md에 기록됨. 숫자·코드·허용오차는 목표에 맞추려고 바꾸지 않았다.</p>
<h3>test_nll ({rel('test_nll'):+.1f}%): 목표값이 다른 실행에서 나옴</h3><ol>
<li><b>구현 오류가 아님</b>: 독립 구현 scvi-tools의 amortised −ELBO({f2(sv_am)})가 Pyro({f2(py_am)})와 같고, 아키텍처·손실식(scVI.py:16-53, 89-98, 369-447, 477-484)을 한 줄씩 대조했다.</li>
<li><b>데이터는 동일</b>: FA held-out 점수 {cv('chk_test_nll', 'fa_heldout_score_ours'):.5f} = repo prepro 출력 −1304.09774 (H1 점검, chk_test_nll.py).</li>
<li><b>목표값의 출처가 다름</b>: 1196.37이 실린 repo results/log-likelihood.ipynb의 FA 값은 {cv('chk_test_nll', 'fa_nll_repo_results_nb'):.2f}로 이 데이터의 FA({f2(fa_ours)})와 {fa_ours - cv('chk_test_nll', 'fa_nll_repo_results_nb'):.1f} 다르다. 같은 그림의 ZINB-WaVE(1205.74)도 prepro 출력(1228.40)과 다르다. CORTEX-scVI.ipynb의 해당 셀(cell-16)은 중단되어 값이 없다. 즉 목표값은 이 repo의 데이터·코드로 재현 가능한 실행의 산출물이 아니다.</li>
<li><b>학습 길이(H2)</b>: 250 epoch에서 test −ELBO가 아직 내려가는 중이다. seed 0을 1,000 epoch 학습하면 {f2(cv('chk_long_training', 'test_nll_tt_e1000'))}로 목표와의 차이가 {cv('chk_long_training', 'gap_to_repo_pct_e1000'):+.1f}%까지 줄어든다(chk_long_training.py, 6절). 따라서 목표값은 repo 노트북의 250 epoch 설정보다 더 오래 학습한 실행일 가능성이 크다. primary 값은 SPEC대로 250 epoch를 유지했다.</li>
<li><b>상대 순위도 다름</b>: repo 결과 노트북에서는 scVI가 FA보다 {-cv('chk_test_nll', 'repo_results_scvi_minus_fa'):.1f} 낮지만, 같은 데이터의 우리 결과에서는 Pyro가 FA보다 {cv('chk_test_nll', 'pyro_minus_fa_ours'):.1f} 높다. 단, FA 점수는 log1p 공간의 연속 밀도를 Jacobian으로 옮긴 값이라 이산 확률(ZINB)과 엄밀히 같은 척도가 아니다.</li></ol>
<h3>mask_frac: repo의 X_zero 파일이 다른 행렬에서 만들어짐</h3><p>5절 참조. 우리 분할·유전자가 repo와 같음이 FA 일치로 확인되어, 차이는 repo에 저장된 손상 파일 쪽에 있다.</p>"""

COMMENT["s13"] = f"""<ul>
<li><b>구조 C(메인 + doc-explorer)</b>: repo 노트북(최대 1.2 MB)을 메인이 직접 읽지 않고 doc-explorer가 설정·저장값을 요약해 왔다. 요약에 'test-time 최적화 옵티마이저가 있으나 셀이 중단됨'이 들어 있었고, 메인이 그 코드(helper.py, scVI.py:500-506, cell-16)를 직접 확인해 <b>test NLL의 정의를 실행 전에 'test-time 최적화 후 −ELBO'로 고정</b>했다. 이 정의 하나가 목표 비교의 기준을 바꿨다.</li>
<li><b>SPEC 선고정 규칙</b>: 허용오차를 학습 전에 SPEC.md·DECISIONS.md에 적었기 때문에, test_nll이 18% 벗어났을 때 허용오차를 늘리는 대신 원인 점검(H1 데이터 동일성, H2 학습 길이)으로 갔다.</li>
<li><b>원인 점검 2개 제한</b>: mask_frac 점검에서 '경계 유전자 교체 또는 다른 분할'이라는 두 가설이 모두 그럴듯하게 남았는데, test_nll용 FA 점검이 우연히 두 가설을 모두 기각했다. 한 점검이 다른 항목의 원인까지 정리한 사례.</li>
<li><b>교차검증 선택</b>: 저자 코드는 TF 1.3/Python 2.7이라 실행 불가 → 같은 모형의 독립 공식 구현(scvi-tools)을 두 번째 패키지로 썼다. 이것이 '우리 코드가 틀렸나'를 가르는 핵심 증거가 됐다.</li>
<li><b>같은 날 1차 시도(리셋됨)</b>: DECISIONS.md 기록상 1차 시도는 test_nll·sil_k7·nmi_k7·ari_k7 등 6개 항목이 EXPLAINED로 끝났다. 이번 시도에서는 repo의 군집·imputation 평가 방식(샘플 z, 샘플 px_rate, 손상 스칼라 버그)을 코드 단위로 맞춘 뒤 군집·imputation이 허용오차 안에 들어왔다. 1차 시도 코드는 리셋으로 지워져 어느 차이가 결정적이었는지는 확인할 수 없다.</li>
<li><b>사용자 메모</b>: '/goal'에 'author-repo는 저자의 논문 분석 git repo의 clone'이라는 메모가 있어, 논문 보충자료 대신 repo 출력을 목표값의 출처로 삼았다.</li></ul>"""

COMMENT["s14"] = f"""<p>이번 시도에서 AI(메인 세션)가 쓴 코드의 수정 내역은 아래 표의 'week10 (attempt 2)' 행이다. 모두 첫 정식 실행 전이거나(초기값, 경로) 교차검증 스크립트의 형식 문제라
결과 수치를 바꾼 오류는 없었다. 그 밖의 의도적 수정: 유전자 순서를 repo처럼 내림차순으로(결과 영향 없음), scvi-tools 그림의 손실 열을 elbo_train으로,
mask_frac 원인 문구를 '미해결'에서 'X_zero 파일 출처 차이'로(FA 점검 후). 'week10' 행은 같은 날 1차 시도의 기록이다.</p>"""

COMMENT["s15"] = """<p><b>팀원 비교</b>: origin/doyun 브랜치는 9주차, origin/SeongHun 브랜치는 8주차까지만 있어 10주차 결과·프롬프트가 없다. 비교 불가.</p>
<p><b>한계</b></p><ul>
<li>저자 TF 코드를 실행할 수 없어 목표값은 저장된 출력이며, test NLL 목표(1196.37)는 생성 실행이 repo에 없다.</li>
<li>repo의 평가가 1회 표본(z, px_rate) 기반이라 seed 잡음이 크다. 우리는 5 seed 평균을 primary로 했다(우리 가정).</li>
<li>test-time 최적화 결과가 seed에 따라 흔들린다(일부 seed에서 악화). repo 절차를 그대로 따랐고 조기 종료 등은 넣지 않았다.</li>
<li>scvi-tools는 epoch 정의·초기화·층 순서가 달라 '같은 설정'은 근사다. CPU만 사용(A100 불필요).</li></ul>"""
