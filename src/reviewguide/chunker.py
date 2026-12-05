"""가이드 마크다운을 '## 제목' 단위 청크로 분할한다. 청크 ID는 `문서#섹션제목`."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str
    doc: str
    heading: str
    text: str
    title: str = ""


def split_markdown(doc: str, text: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    heading, buf, title = "개요", [], ""

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            chunks.append(Chunk(f"{doc}#{heading}", doc, heading, body, title))

    for line in text.splitlines():
        # 새 섹션의 제목을 저장하기 전에 이전 버퍼를 비운다. 그래야 바로 앞 섹션 본문이 새 제목의 인용으로 잘못 연결되지 않는다.
        if line.startswith("## "):
            flush()
            heading, buf[:] = line[3:].strip(), []
        elif line.startswith("# "):
            title = line[2:].strip()
        else:
            buf.append(line)
    flush()
    return chunks


def load_chunks(root: str | Path) -> list[Chunk]:
    out: list[Chunk] = []
    for p in sorted(Path(root).glob("*.md")):
        out.extend(split_markdown(p.stem, p.read_text(encoding="utf-8")))
    return out
