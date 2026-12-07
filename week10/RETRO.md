# RETRO week10 (2차 시도, scVI in Pyro)

## 잘 된 것
- doc-explorer 요약 뒤 메인이 핵심 코드만 직접 읽어(helper.py, scVI.py:500-506, benchmarking.py) 실행 전에 test NLL = "test-time encoder 최적화 후 −ELBO", 손상 스칼라 버그, 샘플 z 군집 방식을 SPEC에 고정했다. 군집·imputation 4개 목표가 허용오차 안에 들어왔다.
- repo가 같은 분할에서 출력한 FA held-out 점수(−1304.09774)를 다시 계산한 점검 하나가 데이터 동일성을 10자리로 증명해, mask_frac 원인과 test_nll 목표값 출처 문제를 동시에 정리했다.
- scvi-tools 교차검증이 Pyro amortised −ELBO와 1% 안에서 일치해 "우리 코드 오류" 가설을 배제했다. 1,000 epoch 점검으로 test_nll 차이의 79%가 학습 길이임을 보였다.

## 턴·시간이 든 것
- .ipynb를 Read로 열면 offset이 무시되고 노트북 전체가 렌더링되어 큰 토큰을 썼다. ipynb는 Grep 또는 json 파싱으로만 읽어야 한다.
- xv_scvitools.py를 API 확인 없이 바로 본 실행해 두 번 다시 돌렸다(기록 키, tensor 저장, 부호). 약 18분 손실.
- PDF 렌더러가 없어 PyMuPDF 텍스트 추출로 우회했다. 백그라운드 학습 대기에 파일 확인 루프를 여러 번 썼다.

## 스킬 변경 제안 (수정하지 않음)
- Triage: 목표값이 repo 결과 노트북에서 오면, 같은 데이터로 재현 가능한 다른 방법 점수(예: FA)를 앵커로 먼저 재계산해 목표의 출처를 확인하는 단계를 추가.
- 구현: 교차검증 패키지도 1 epoch 스모크 테스트 후 본 실행. 프로토콜 epoch에서 수렴 전이면 학습 길이 점검을 기본 추가 분석으로.
- 가능도 목표와 군집 목표가 학습 길이에 따라 반대로 움직일 수 있음을 SPEC 작성 시 명시.
