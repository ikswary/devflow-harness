"""결과 파일 「자식 목록」의 행 읽기. spawn_children.py(만들기)와 screen.py(화면의 셈과 질문)가 함께 쓴다.

행 하나는 {title, meta(행 키 `- 키: 값`), body(`#### 절` → 글)}다. 선택지 행은 행 키 `- option: 묶음/안`(여럿이면 쉼표)이고,
제목이 `[백로그]`로 시작하는 행과 option 키 없는 옛 `[안 …]` 행은 바로 돌지 않는다.
"""
import hashlib
import re

import devflow_lib
import kinds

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


ASKED_ROWS_LINE = "물은 행: "   # 화면 끝의 메인 몫 줄. 남긴 화면(screen-shown.md)에 함께 남는다


def asked_rows(children):
    """사람의 답이 고르거나 받아들이는 행의 지문: 선택지 행의 (제목, kind, 안)과 행 기준 kind 행의 (제목, 판정 기준).
    화면이 이 값을 남기고 자식 만들기가 다시 계산해, 물은 뒤에 그 행이 바뀌었으면 만들지 않는다. 해당 행이 없으면 빈 글.
    그 밖의 고침(범위, 건드릴 파일, 형식)은 값에 들지 않는다."""
    parts = []
    for c in children:
        kind = c["meta"].get("kind", "")
        if row_options(c):
            parts.append("안|{}|{}|{}".format(c["title"], kind, ",".join(sorted(row_options(c)))))
        if kind in kinds.ROW_CRITERIA_KINDS:
            lines = [l.strip() for l in c["body"].get("판정 기준", "").splitlines() if l.strip()]
            parts.append("기준|{}|{}".format(c["title"], "\n".join(lines)))
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:12] if parts else ""


def shown_asked_rows(shown):
    """남긴 화면에 적힌 지문. 없으면 None."""
    m = re.search(r"^" + re.escape(ASKED_ROWS_LINE) + r"([0-9a-f]+)", shown or "", re.M)
    return m.group(1) if m else None


def title_key(title):
    """머리 파일이 제목을 되읽는 꼴(대괄호로 싸인 제목은 목록, ` #` 뒤는 주석으로 읽힌다). 행의 제목과 만든 task의 제목을 견줄 때 쓴다."""
    return str(devflow_lib.parse_meta(["title: " + str(title)]).get("title", ""))


def backlog_row(child):
    return child["title"].lstrip().startswith("[백로그]")


ONE_MAIN_ROW = "본 task는 하나: 바로 도는 행이 {}개({}) — 시작 task가 다른 부분은 한 실행에 섞지 않는다. 이번 실행의 부분만 두고 나머지는 `[백로그]` 행으로 쓰거나, 갈림길이면 행마다 `- option:`을 단다"
ONE_BRANCH_GROUP = "갈림길은 한 묶음만: {} — 본 task의 선택지는 묶음 하나로 쓴다"
BRANCH_WITHOUT_OPTIONS = "`[갈림길]` 질문이 있는데 `- option:` 행이 없다 — 고르면 생기는 행마다 안을 단다((나)의 행을 쓰지 않는 갈림길도 (가)의 행에는 단다). 안이 없으면 답과 상관없이 그 행이 생긴다"


def main_row_problems(children, decide_cell, count=True):
    """본 task를 하나만 내는 kind의 자식 목록이 물어도 되는 꼴인지. 문제 줄의 목록(없으면 빈 목록).
    옛 `[안 …]` 제목 행도 바로 도는 행으로 센다(option 키가 없으면 전부 `대기`로 생긴다)."""
    out, groups = [], {}
    for c in children:
        for o in row_options(c):
            if OPTION_RE.match(o):
                groups.setdefault(o.split("/", 1)[0], set()).add(o.split("/", 1)[1])
    plain = [c["title"] for c in children if not row_options(c) and not backlog_row(c)]
    if len(groups) > 1:
        out.append(ONE_BRANCH_GROUP.format(", ".join(sorted(groups))))
    worst = plain
    for g, alts in groups.items():
        for a in sorted(alts):
            live = plain + [c["title"] for c in children if g + "/" + a in row_options(c) and not backlog_row(c)]
            worst = live if len(live) > len(worst) else worst
    if count and len(worst) > 1:   # count: 본 task 하나 규칙이 걸리는 task인가(1.3.1 앞에 시작한 것은 세지 않는다)
        out.append(ONE_MAIN_ROW.format(len(worst), ", ".join(worst)))
    if not groups and re.search(r"^- \[갈림길\]", decide_cell or "", re.M):
        out.append(BRANCH_WITHOUT_OPTIONS)
    return out
