"""unified diff를 규칙으로 점검해 체크리스트를 만들고 가이드 섹션을 인용 연결한다.

비밀값 의심 줄은 값을 출력하지 않고 위치만 보고한다.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict

WARN_LINES = 400
BLOCK_LINES = 800

_SECRET = re.compile(r"""(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[=:]\s*["'][^"']+["']""")
_LOG = re.compile(r"(^|[^\w.])(print\(|console\.log\()")
_TODO = re.compile(r"\b(TODO|FIXME)\b(?!.*#\d+)")
_BARE_EXCEPT = re.compile(r"^\s*except\s*:")
_LOCK_OR_GEN = re.compile(r"(package-lock\.json|yarn\.lock|poetry\.lock|\.min\.js)$")


@dataclass
class Finding:
    rule: str
    severity: str  # BLOCK | WARN | INFO
    message: str
    guide: str  # 가이드 청크 ID (문서#섹션)
    file: str = ""
    line: int = 0


def is_test_path(path: str) -> bool:
    p = path.replace("\\", "/").lower()
    name = p.rsplit("/", 1)[-1]
    return "/tests/" in "/" + p or name.startswith("test_") or ".test." in name or ".spec." in name


def parse_diff(diff: str) -> dict:
    """{path: {'added': [(lineno, text)], 'removed': int}}"""
    files: dict[str, dict] = {}
    cur, new_ln = None, 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            path = path[2:] if path.startswith("b/") else path
            cur = path
            files.setdefault(cur, {"added": [], "removed": 0})
        elif raw.startswith("--- "):
            continue
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            new_ln = int(m.group(1)) if m else 0
        elif cur is not None:
            # 새 파일에 실제로 남는 추가·문맥 줄만 새 파일의 줄 번호를 전진시킨다. 삭제 줄은 규모 집계에만 포함한다.
            if raw.startswith("+"):
                files[cur]["added"].append((new_ln, raw[1:]))
                new_ln += 1
            elif raw.startswith("-"):
                files[cur]["removed"] += 1
            else:
                new_ln += 1
    return files


def check_diff(diff: str) -> list[Finding]:
    files = parse_diff(diff)
    out: list[Finding] = []
    # 여러 파일 변경을 합산하되 자동 생성물과 잠금 파일은 리뷰 규모 기준에서 제외한다. 개별 규칙은 추가된 줄만 검사한다.
    changed = sum(len(f["added"]) + f["removed"]
                  for p, f in files.items() if not _LOCK_OR_GEN.search(p))
    if changed > BLOCK_LINES:
        out.append(Finding("DC001", "BLOCK", f"변경 {changed}줄: {BLOCK_LINES}줄 초과, 분리 필요", "pr-size#기준"))
    elif changed > WARN_LINES:
        out.append(Finding("DC001", "WARN", f"변경 {changed}줄: {WARN_LINES}줄 권장 초과", "pr-size#기준"))
    src = [p for p in files if not is_test_path(p) and p.endswith((".py", ".js", ".ts", ".java", ".kt"))]
    tests = [p for p in files if is_test_path(p)]
    if src and not tests:
        out.append(Finding("DC004", "WARN", "소스 변경이 있으나 테스트 파일 변경이 없음",
                           "testing#신규 기능과 버그 수정"))
    for path, f in files.items():
        for ln, text in f["added"]:
            if _TODO.search(text):
                out.append(Finding("DC002", "WARN", "이슈 번호 없는 TODO/FIXME 추가", "pr-size#미완성 코드", path, ln))
            if not is_test_path(path) and _LOG.search(text):
                out.append(Finding("DC003", "WARN", "print/console.log 추가: 공용 로거 사용", "error-handling#로깅", path, ln))
            if _SECRET.search(text):
                out.append(Finding("DC005", "BLOCK", "비밀값 하드코딩 의심 (값은 출력하지 않음)", "security#비밀값", path, ln))
            if _BARE_EXCEPT.match(text):
                out.append(Finding("DC006", "WARN", "빈 except 추가: 구체 타입으로 잡고 로그/재던지기", "error-handling#예외 처리", path, ln))
    return out


def to_dicts(findings: list[Finding]) -> list[dict]:
    return [asdict(f) for f in findings]
