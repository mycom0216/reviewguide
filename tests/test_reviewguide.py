import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewguide.bm25 import tokenize
from reviewguide.chunker import split_markdown
from reviewguide.diffcheck import check_diff, is_test_path, parse_diff
from reviewguide.evaluate import run_eval
from reviewguide.rag import ReviewGuide

DIFF_SRC = """--- a/app/service.py
+++ b/app/service.py
@@ -1,3 +1,8 @@
 import os
+API_KEY = "sk-fake-12345"
+# TODO fix later
+print("debug")
+try:
+    run()
+except:
+    pass
"""

DIFF_WITH_TEST = """--- a/app/a.py
+++ b/app/a.py
@@ -1,1 +1,2 @@
 x = 1
+y = 2
--- a/tests/test_a.py
+++ b/tests/test_a.py
@@ -1,1 +1,2 @@
 import a
+assert a.y == 2
"""


def big_diff(n):
    body = "\n".join(f"+line{i}" for i in range(n))
    return f"--- a/x.py\n+++ b/x.py\n@@ -0,0 +1,{n} @@\n{body}\n"


class TestRag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mate = ReviewGuide.from_dir()

    def test_tokenize_korean_bigrams(self):
        self.assertEqual(tokenize("커버리지"), ["커버", "버리", "리지"])
        self.assertNotIn("나요", tokenize("몇 줄인가요 하나요"))

    def test_chunk_id_is_doc_and_heading(self):
        cs = split_markdown("d", "# T\n## A\nx\n## B\ny")
        self.assertEqual([c.id for c in cs], ["d#A", "d#B"])

    def test_answer_cites_source(self):
        a = self.mate.ask("PR은 몇 줄 이하가 좋나요?")
        self.assertFalse(a.abstained)
        self.assertEqual(a.citations[0].chunk_id, "pr-size#기준")
        self.assertIn("pr-size#기준", a.text)

    def test_abstains_out_of_scope(self):
        self.assertTrue(self.mate.ask("점심 메뉴 추천해줘").abstained)

    def test_golden_quality_gate(self):
        r = run_eval(self.mate)
        self.assertGreaterEqual(r["hit@3"], 0.9, r["misses"])
        self.assertGreaterEqual(r["abstain_accuracy"], 0.75)
        self.assertEqual(r["false_abstain_rate"], 0.0)


class TestDiff(unittest.TestCase):
    def test_parse_line_numbers(self):
        f = parse_diff(DIFF_SRC)["app/service.py"]
        self.assertEqual(f["added"][0], (2, 'API_KEY = "sk-fake-12345"'))

    def test_rules_fire(self):
        rules = {f.rule for f in check_diff(DIFF_SRC)}
        self.assertEqual(rules, {"DC002", "DC003", "DC004", "DC005", "DC006"})

    def test_secret_value_never_printed(self):
        for f in check_diff(DIFF_SRC):
            self.assertNotIn("sk-fake-12345", f.message)

    def test_test_file_change_suppresses_dc004(self):
        self.assertNotIn("DC004", {f.rule for f in check_diff(DIFF_WITH_TEST)})

    def test_size_thresholds(self):
        self.assertNotIn("DC001", {f.rule for f in check_diff(big_diff(400))})
        warn = [f for f in check_diff(big_diff(401)) if f.rule == "DC001"]
        self.assertEqual(warn[0].severity, "WARN")
        block = [f for f in check_diff(big_diff(801)) if f.rule == "DC001"]
        self.assertEqual(block[0].severity, "BLOCK")

    def test_todo_with_issue_number_is_ok(self):
        d = "--- a/a.py\n+++ b/a.py\n@@ -0,0 +1,1 @@\n+# TODO #123 later\n"
        self.assertNotIn("DC002", {f.rule for f in check_diff(d)})

    # 규칙이 검출되어도 안내 문서의 절 번호가 바뀌면 사용자가 근거를 찾지 못한다. 모든 규칙 링크가 실제 청크에 연결되는지 본다.
    def test_every_finding_links_to_existing_guide_section(self):
        mate = ReviewGuide.from_dir()
        for f in check_diff(DIFF_SRC) + check_diff(big_diff(900)):
            self.assertIn(f.guide, mate.by_id)

    def test_is_test_path(self):
        self.assertTrue(is_test_path("tests/test_a.py"))
        self.assertTrue(is_test_path("web/a.spec.ts"))
        self.assertFalse(is_test_path("app/service.py"))


if __name__ == "__main__":
    unittest.main()
