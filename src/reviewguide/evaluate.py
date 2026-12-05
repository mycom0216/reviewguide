"""골든셋 평가: hit@1/hit@3(정답 문서), 기권 정확도, 오기권율."""
from __future__ import annotations
import json
from pathlib import Path

from .rag import ReviewGuide

_bundled_golden = Path(__file__).resolve().parent / "_eval" / "golden.json"
DEFAULT_GOLDEN = _bundled_golden if _bundled_golden.is_file() else Path(__file__).resolve().parents[2] / "eval" / "golden.json"


def run_eval(mate: ReviewGuide, golden_path: str | Path = DEFAULT_GOLDEN) -> dict:
    items = json.loads(Path(golden_path).read_text(encoding="utf-8"))
    # 정답 문서가 있는 사례만 검색 적중률의 분모가 된다. 답을 보류해야 하는 사례는 별도 집합이므로 무조건 답하는 정책이 좋은 점수를 받지 않는다.
    ans = [i for i in items if i["expect_doc"]]
    una = [i for i in items if not i["expect_doc"]]
    h1 = h3 = false_abstain = correct_abstain = 0
    misses = []
    for it in ans:
        a = mate.ask(it["question"])
        docs = [c.doc for c in a.citations]
        if a.abstained:
            false_abstain += 1
        if docs[:1] == [it["expect_doc"]]:
            h1 += 1
        if it["expect_doc"] in docs[:3]:
            h3 += 1
        else:
            misses.append(it["question"])
    for it in una:
        if mate.ask(it["question"]).abstained:
            correct_abstain += 1
    n = max(len(ans), 1)
    return {
        "answerable": len(ans), "unanswerable": len(una),
        "hit@1": round(h1 / n, 3),
        "hit@3": round(h3 / n, 3),
        "false_abstain_rate": round(false_abstain / n, 3),
        "abstain_accuracy": round(correct_abstain / max(len(una), 1), 3),
        "misses": misses,
    }
