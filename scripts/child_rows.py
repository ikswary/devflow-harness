"""결과 파일 「자식 목록」의 행 읽기. spawn_children.py(만들기)와 screen.py(화면의 셈과 질문)가 함께 쓴다.

행 하나는 {title, meta(행 키 `- 키: 값`), body(`#### 절` → 글)}다. 선택지 행은 행 키 `- option: 묶음/안`(여럿이면 쉼표)이고,
제목이 `[백로그]`로 시작하는 행과 option 키 없는 옛 `[안 …]` 행은 바로 돌지 않는다.
"""
import re

import devflow_lib

OPTION_RE = re.compile(r"^[^/\s,]+/[^/\s,]+$")


def parse_children(result_text):
    top = devflow_lib.sections(result_text, level=2)
    block = top.get("자식 목록")
    if block is None:
        return None, []
    criterion = ""
    for line in block.splitlines():
        if line.startswith("나눈 기준:"):
            criterion = line.split(":", 1)[1].strip()
    children = []
    current = None
    sub = None
    for line in block.splitlines():
        if line.startswith("### 자식:"):
            current = {"title": line.split(":", 1)[1].strip(), "meta": {}, "body": {}}
            children.append(current)
            sub = None
        elif current is None:
            continue
        elif line.startswith("#### "):
            sub = line[5:].strip()
            current["body"][sub] = []
        elif sub is not None:
            current["body"][sub].append(line)
        elif line.startswith("- ") and ":" in line:
            key, raw = line[2:].split(":", 1)
            current["meta"][key.strip()] = raw.strip()
    for c in children:
        c["body"] = {k: "\n".join(v).strip() for k, v in c["body"].items()}
    return criterion, children


def split_list(raw):
    return [x.strip() for x in raw.split(",") if x.strip()]


def row_options(child):
    return split_list(child["meta"].get("option", ""))


def parked(child):
    """바로 돌지 않는 행: `[백로그]` 행과 option 키 없는 옛 `[안 …]` 행(고른 안인지 스크립트가 모른다)."""
    title = child["title"].lstrip()
    return title.startswith("[백로그]") or (title.startswith("[안") and not row_options(child))
