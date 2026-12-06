"""의존성 없는 BM25. 한글은 글자 bigram, 질문 어미성 bigram은 제거한다."""
from __future__ import annotations
import math
import re
from collections import Counter

_TOKEN = re.compile(r"[A-Za-z0-9_\-.]+|[가-힣]+")
# 질문 어미/조사 성격의 흔한 bigram (검색 변별력 없음)
STOP = frozenset(
    "어떻 떻게 하나 나요 되나 되면 인가 가요 있으 으면 알려 려줘 얼마 마인 언제 며칠 안에 "
    "먼저 하죠 해야 야 하 무엇 엇이 이었 었나 가능 능한 한가 에서 에는 하면 하는 는지 지요 "
    "주세 세요 해줘 대해 에게 어디 어느 무슨 뭘 뭐 써도 해도 도 되 몇 가요 하나요 "
    "인지 는가 은가 까요 할까 줄까".split()
)


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for m in _TOKEN.findall(text.lower()):
        if "가" <= m[0] <= "힣":
            out.extend([m] if len(m) == 1 else [m[i:i + 2] for i in range(len(m) - 1)])
        else:
            out.append(m)
    return [t for t in out if t not in STOP]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokenize(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(docs)) if docs else 0.0
        self.n = len(docs)
        df: Counter = Counter()
        for c in self.tf:
            df.update(c.keys())
        self.df = df

    # 여러 문서에서 흔히 등장하는 단어와 일부 문서에만 나오는 단어를 같은 근거로 보지 않습니다.
    # IDF는 드문 검색어를 더 구별력 있게 반영하는 값입니다. 이 점수는 검색 순위이지 코드 검토 결과가 맞을 확률이 아닙니다.
    def idf(self, term: str) -> float:
        # 인덱스에 없는 용어는 df=0 -> 가장 희귀한 용어로 취급
        d = self.df.get(term, 0)
        return math.log(1 + (self.n - d + 0.5) / (d + 0.5))

    # 질문의 같은 토큰은 한 번만 계산한다. 각 문서의 반복은 점수를 높이지만 BM25 분모가 증가 폭을 줄여 단어 반복만으로 순위가 과도하게 높아지는 것을 막는다.
    def score(self, q_tokens: list[str], i: int) -> float:
        s, tf, dl = 0.0, self.tf[i], self.len[i]
        for t in set(q_tokens):
            f = tf.get(t, 0)
            if f:
                s += self.idf(t) * f * (self.k1 + 1) / (
                    f + self.k1 * (1 - self.b + self.b * dl / self.avg))
        return s

    def search(self, query: str, k: int = 3) -> list[tuple[int, float]]:
        q = tokenize(query)
        ranked = sorted(((i, self.score(q, i)) for i in range(self.n)),
                        key=lambda x: -x[1])
        return [r for r in ranked[:k] if r[1] > 0]
