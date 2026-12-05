from __future__ import annotations
import argparse
import json
import sys

from .diffcheck import check_diff
from .evaluate import run_eval
from .rag import ReviewGuide
from .server import serve


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="reviewguide")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask")
    a.add_argument("question")
    c = sub.add_parser("checkdiff")
    c.add_argument("file", help="unified diff 파일 경로 (- 이면 stdin)")
    sub.add_parser("eval")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)
    mate = ReviewGuide.from_dir()
    code = 0
    if args.cmd == "ask":
        r = mate.ask(args.question)
        print(r.text)
        print("\n(기권)" if r.abstained else "\n근거: " + ", ".join(x.chunk_id for x in r.citations))
    elif args.cmd == "checkdiff":
        # 파일과 표준입력은 모두 unified diff 텍스트로 합류한다. 차단 항목만 종료 코드 1로 전달해서 일반 주의와 CI 차단의 의미를 구분한다.
        text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
        findings = check_diff(text)
        if not findings:
            print("점검 항목 없음")
        for f in findings:
            loc = f" {f.file}:{f.line}" if f.file else ""
            print(f"[{f.severity}] {f.rule}{loc} {f.message}")
            ch = mate.by_id.get(f.guide)
            first = ch.text.splitlines()[0].strip() if ch else ""
            print(f"    근거 {f.guide}: {first}")
        if any(f.severity == "BLOCK" for f in findings):
            code = 1
    elif args.cmd == "eval":
        print(json.dumps(run_eval(mate), ensure_ascii=False, indent=2))
    else:
        serve(mate, args.port)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
