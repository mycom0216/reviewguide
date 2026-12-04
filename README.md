# ReviewGuide

팀 코드리뷰 가이드 RAG — **규정 인용 + 근거 없으면 기권 + diff 체크리스트**. 외부 의존성 없음(Python 표준 라이브러리).
코퍼스는 직접 만든 **가상 팀 규정**입니다.

## 실행
```powershell
cd reviewguide
$env:PYTHONPATH = "src"
python -m reviewguide ask "PR은 몇 줄 이하가 좋나요?"
python -m reviewguide checkdiff my.diff     # BLOCK 항목이 있으면 종료 코드 1
python -m reviewguide eval                   # 골든셋 평가
python -m reviewguide serve                  # http://127.0.0.1:8000
python -I -m unittest discover -s tests
```

설치 후에는 `python -m pip install .`을 실행하고, 다른 디렉터리에서도 `reviewguide eval`로 내장 예제의 평가를 실행할 수 있습니다.

## 구조
```
data/guides/        가상 규정 6개 (pr-size, naming, error-handling, testing, security, review-tone)
src/reviewguide/    chunker · bm25 · rag · diffcheck · evaluate · cli · server
eval/golden.json    골든셋 (답변 12 + 기권 4)
docs/               요구사항 분석서·명세서, 개발일정표, 포트폴리오, 순서도, 데이터 정의서
```

## diff 규칙
| 규칙 | 심각도 | 내용 |
|---|---|---|
| DC001 | WARN/BLOCK | 변경 400줄 초과 / 800줄 초과 |
| DC002 | WARN | 이슈 번호 없는 TODO/FIXME |
| DC003 | WARN | print/console.log 추가 (테스트 파일 제외) |
| DC004 | WARN | 소스 변경은 있고 테스트 변경 없음 |
| DC005 | BLOCK | 비밀값 하드코딩 의심 (값은 출력하지 않음) |
| DC006 | WARN | 빈 `except:` 추가 |

## 현재 평가 (가상 코퍼스, 회귀 방지용)
hit@1 1.00 · hit@3 1.00 · 오기권 0.00 · 기권 정확도 1.00 · 단위 테스트 13개 통과

한계는 [포트폴리오](docs/04_포트폴리오.md)를 참고하세요.
