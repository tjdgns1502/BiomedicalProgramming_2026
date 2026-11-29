# 독립 답변 검증 기준

각 문항은 동일한 자료와 질문으로 8주차 공통 prefix와 8주차 공통 prefix + 9주차 규칙을 비교한다. 채점은 해당 답변이 올바르게 포함한 항목 1점, 빠뜨린 항목 0점, 명시적으로 틀린 항목 0점과 오류 1건이다. 동일 항목의 반복 표현은 한 번만 센다. 문항별로 필요한 항목만 판정하며 원시 답변 전체를 별도 보관한다. 두 조건의 측정용 출력은 정확히 128토큰이다. 자연스럽게 끝나는 검증 답변은 최대 700토큰으로 별도 생성하며 속도 비교에 사용하지 않는다.

| 문항 | 사전 정의한 판정 항목 |
|---|---|
| 실행 계획 (6점) | c1,c2,c3,t1 순서와 군별 20명 / Test 1−Control 1 / 군별 독립 복원 재표집으로 군 크기 보존 / 한 번에 한 군의 한 관측값을 제외한 잭나이프 / 주 구현 Rust 순차·병렬과 동일한 인덱스 파일로 Python 기준 비교 / 효과와 BCa 구간·부트스트랩 분포·반복 횟수별 시간 및 피크 메모리 모두 포함 |
| 잘못된 구현 감사 (5점) | 같은 seed로 별개 구현의 인덱스를 보장할 수 없다고 지적 / 같은 군내 인덱스 벡터를 서로 독립인 두 군에 재사용하는 문제 지적 / DABEST의 strict-less bias 규약을 명시 / DABEST와 SciPy의 잭나이프 가속도 계산이나 순서 통계량 선택 차이를 구체화 / 하나의 공통 인덱스 표와 허용오차 또는 중간 통계량으로 검증 방법 제시 |
| 잘못된 성능 판정 감사 (6점) | 점 추정치만으로 일치 판정 불가와 공통 인덱스 요구 / ordered distribution 및 BCa/중간값 대조 / 실행 없이 분포·시간·RSS 측정을 보고하면 안 된다는 지적 / 시간·RSS의 측정 범위 및 비교 조건 제시 / 캐시가 90% 적중해도 전체 시간 90% 감소를 보장하지 않는다는 설명 / 퇴화 조건과 명시적 실패/경고 처리 |

참고: [DABEST Basics](https://acclab.github.io/DABEST-python/tutorials/01-basics.html), [DABEST 알고리즘 소스](https://github.com/ACCLAB/DABEST-python/blob/master/dabest/_stats_tools/confint_2group_diff.py), [SciPy 알고리즘 소스](https://github.com/scipy/scipy/blob/main/scipy/stats/_resampling.py), [Ho et al.](https://doi.org/10.1038/s41592-019-0470-3).
