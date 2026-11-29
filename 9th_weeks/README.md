# 9주차 · Rust로 평균 차이와 BCa 신뢰구간 구하기

## 한눈에 보는 결론

- **두 집단은 평균이 얼마나 달랐나?** DABEST의 모의자료에서는 처치군 평균이 대조군보다 **0.4803 단위 높았다.** 같은 절차로 표본을 다시 뽑았을 때 생길 수 있는 변동을 반영한 BCa 95% 신뢰구간은 **0.2052–0.7736**이었다. 이 모의 예제에서는 0이 구간에 포함되지 않았다.
- **Rust로 바꿔도 계산 결과가 같았나?** Python과 Rust가 같은 대상을 다시 뽑도록 재표집 인덱스 파일을 공유했다. Rust 1스레드와 4스레드의 결과는 모두 같았고, Python과도 최대 **2.67×10⁻¹⁵**만 달랐다. 평균 차이뿐 아니라 재표집 순서와 신뢰구간 계산의 중간값도 대조했다.
- **병렬 실행은 언제 빨랐나?** 5,000번 다시 뽑을 때는 1스레드가 **0.438 ms**, 4스레드가 **0.667 ms**였다. 250,000번에서는 **18.126 → 14.265 ms**로 4스레드가 약 **21.3%** 빨랐다. 작은 작업에서는 스레드를 준비하고 나누는 비용이 이득을 앞설 수 있다.
- **큰 Qwen이 검증을 더 잘했나?** 9주차 보충 지시 조건에서 **4B 4점 → 30B 5점 → 80B 9점**으로 개선됐다. 80B도 신뢰구간의 끝을 고르는 식과 Rust·Python 수치 대조의 일부를 빠뜨렸다. 답변은 17개 기준표로 채점했고, 통계 수치의 일치는 Rust와 Python을 실행해 확인했다.
- **캐시가 많이 적중하면 답도 그만큼 빨라지나?** 같은 9주차 자료를 반복했을 때 입력 토큰 **96.5%**가 적중해 첫 텍스트는 **92.3 → 58.3 ms**로 빨라졌다. 전체 응답은 **2.584 → 2.553초**로 약 **1.2%** 줄었다. 캐시는 앞에서 읽었던 입력의 계산을 재사용하며, 이 실험에서 답변 128토큰을 쓰는 시간은 계속 필요했다.

## 논문부터 prefix 검증까지

1. Ho 등의 논문에서 원자료와 효과크기, 불확실성을 한 그림에 보여 주는 이유를 파악했다. 과제에서는 DABEST의 Control 1과 Test 1 모의자료를 각각 20개씩 만들고 평균 차이를 구했다. [Ho et al.](https://doi.org/10.1038/s41592-019-0470-3) · [저자 사전출판본](https://doi.org/10.1101/377978) · [DABEST 공식 예제](https://acclab.github.io/DABEST-python/tutorials/01-basics.html)
2. 군마다 원래 표본 수만큼 독립적으로 복원추출하고, 한 번에 한 군의 관측값 하나를 빼는 잭나이프로 BCa 가속도를 계산했다. Rust 병렬 작업자는 입력을 읽기 전용으로 공유하고 서로 다른 출력 칸에 기록해 행 순서를 보존한다. [Rust 구현](analysis/bca.rs) · [Python 기준 구현](analysis/reference.py) · [DABEST BCa 소스](https://github.com/ACCLAB/DABEST-python/blob/master/dabest/_stats_tools/confint_2group_diff.py)
3. 반복 횟수 네 가지에서 총 306,000개 재표집 값을 Python과 대조했다. 5,000회에서 평균 차이 **0.4802904854**, BCa 95% 구간 **[0.2051607727, 0.7736472296]**, 0기반 끝점 순위 **145, 4893**을 얻었다. 동점·불균형 자료, 상수 자료와 잘못된 인덱스도 검사했다. [수치 검증](results/validation.json) · [독립 검토](results/independent-validation.md) · [경계 사례](results/edge-checks.txt)
4. **9주차 prefix를 만들었다.** 8주차의 공통 검토 지시를 맨 앞에 두고, 9주차 보충 지시로 독립군 복원추출, BCa 동률·퇴화 처리, Rust 순차·병렬과 Python의 공통 인덱스 검증을 추가했다. 그 뒤에 Ho 논문 5쪽 발췌, DABEST·과제 근거, 질문을 붙였다. [공통 prefix 원문](model-review/common-prefix.md) · [9주차 보충 지시 원문](model-review/week09-system-addendum.md)
5. **A100에서 속도와 답변 품질을 따로 검증했다.** 속도는 같은 9주차 입력으로 캐시 끔·신규·8주차 뒤·9주차 반복을 비교했다. 품질은 같은 9주차 질문 세 개에 보충 지시를 넣고 뺀 여섯 입력을 Qwen 4B·30B·80B와 Sol Ultra에 보내 17개 기준으로 채점했다. [prefix 전체 실행 과정과 결과](model-review/README.md) · [실제 답변 대조](model-review/review.md)

## 그림과 성능 자료

[효과크기와 부트스트랩 분포](results/estimation.png) · [BCa 구간](results/intervals.png) · [실행시간과 최대 RSS](results/performance.png) · [반복 실행 기록](results/performance.csv)

## 분석 재실행

Linux 또는 WSL에서 Rust 2024 edition을 지원하는 `rustc`, C 링커(`cc`)와 libc 개발 파일, `uv`, GNU time이 필요하다. `analysis/`에서 모의자료와 공통 인덱스를 생성하고, 순차·병렬 실행, 대조, 그림 생성을 한 번에 실행한다. `results/`에는 기존 실측 결과를 보관했다.

```bash
cd 9th_weeks/analysis
uv venv --python 3.12 pyenv
uv pip install --python pyenv/bin/python numpy scipy matplotlib
bash run.sh
```

표본 생성은 레거시 NumPy seed 9999, 재표집은 seed 12345를 사용했다. 실수 비교 절대 허용오차는 `1e-12`다. 공식 예제 수치와는 표시 자릿수까지 대조했다. 실행시간은 인덱스 읽기·검증 이후부터의 분석 구간이며 최대 RSS는 프로세스 전체 기준이다. 기록된 CPU는 Xeon Gold 6342이고 시간과 메모리는 실행 환경에 따라 달라진다.
