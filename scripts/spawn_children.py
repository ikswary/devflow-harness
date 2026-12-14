"""부모 task의 result.md 「자식 목록」 절에서 자식 task의 머리 파일을 만든다.

메인이 손으로 옮겨 적지 않기 위한 스크립트다. 부모가 승인된 뒤에 돌린다.

사용:
  python spawn_children.py {실행 폴더} {부모 task id} [--dry-run] [--depends-on T012] [--now "시각"]
                           [--option 묶음/안,…] [--backlog-option 묶음/안,…] [--replace] [--over-cap [백로그]]

- 자식 목록의 형식은 formats.md 「자식 목록」을 따른다.
- `depends_on`에 형제의 제목을 적으면 그 형제의 새 id로 바꾼다. 이미 있는 task id(T숫자)는 그대로 둔다.
- 같은 흐름의 코드 task(등록표 `auto_depends_in_flow`, 문서 행 제외)는 이 목록의 앞 코드 형제 가운데 「건드릴 파일」이 겹치는
  행 모두와 「시그니처와 결정 번호」에 `[계약]`이 든 행 모두에 자동으로 의존한다(부모가 1.3.1부터 시작한 task일 때.
  recon.md `- 덧붙이기 파일:`의 파일은 겹침으로 세지 않고 의존성 목록 파일은 겹침으로 센다). 1.3.1 앞에 시작한 부모는 바로 앞 형제.
- 영역 규칙(부모가 1.1.0부터 시작한 task일 때, devflow_lib.uses_domain_rules): 상세 정본에서 화면 id가 붙은 인수 기준을
  `closes_ac`에 둔 구현 행은 fe-implementation이어야 한다(아니면 종료 코드 3. 같은 번호가 두 정본에 있으면 `! 인수 기준 중복:`
  줄만 낸다). 수정 행은 인수 기준의 화면 id·`[계약]`·화면 경로에서, 화면 구현이 아닌 구현 행은 화면 경로에서 영역 판정 문장을
  「판정 기준」 끝(`(스크립트 주입: 영역 판정)` 줄 아래)에 넣는다. 「건드릴 파일」이 모두 프로젝트 설정의 문서 경로인 행(문서 행)은
  자동 의존(겹침·`[계약]`이든 바로 앞 행이든)을 받지 않고 그 흐름의 앞 코드 행으로도 세지 않는다.
- --depends-on: 모든 자식에 공통으로 더할 의존(예: 답을 반영하는 변경 task).
- --now: 자식의 `created` 값. 없으면 지금 시각(`YYYY-MM-DD HH:MM:SS`, `task_set.py new`와 같은 꼴).
- 자식마다 `criteria.orig.md`(만들 때의 판정 기준)를 함께 쓴다.
- 코드 task 행(백로그·고르지 않은 안 밖)의 흐름에 flow.md가 없으면 함께 만든다(`status: 폴더 없음`, `role`, `round`).
  메인은 폴더를 만들 때 branch·dir·status를 채운다.
- 제목이 `[백로그]`로 시작하는 행은 `status: 백로그`로 만든다.
- --option 묶음/안,…: 행 키 `- option: 수정안/가`(여럿이면 `배포/나, 배포/다`)가 있는 행 가운데 고른 안이 하나라도 든 행과
  option 키가 없는 행만 만든다. 한 묶음에서 여럿을 골라도 된다. 받아들임(만들 행 없음)은 `V-02/없음`.
  option 행이 있는 묶음을 고르지 않으면 종료 코드 3. option 키 없는 옛 `[안 …]` 제목 행은 전부 만들고 코드 차례에 끼우지 않는다.
- --backlog-option 묶음/안,…: 사용자가 백로그로 남기라고 답한 안. 그 안이 든 행(고른 안이 함께 들지 않은 것)을 `백로그`로
  만든다(코드 차례 밖). 그 밖의 고르지 않은 안의 행은 만들지 않는다. 이 옵션의 묶음도 고른 묶음으로 센다.
- --replace: 변경 task의 자식 목록을 제목과 flow가 함께 같은 기존 task와 짝짓는다. 짝이 `대기`면 id·parent·created·status·
  승인 기록을 두고 본문 절·depends_on·closes_ac·partial_ac·difficulty·one_line만 바꾼다(depends_on은 행의 의존과 같은 흐름
  차례에, 원래 의존 가운데 아직 `완료`가 아닌 것을 남긴다). 짝이 대기가 아니거나 둘이면 종료 코드 3. 짝 없는 행은 새 task로
  만들고, 짝 없는 기존 형제 task는 출력에 찍는다.
- 수정 세대: 부모가 재검증이면 수정 행의 `fix_generation`은 그 재검증이 의존하는 수정의 최대 세대 + 1(흐름별·전체 검증은 0).
  run.md 「이번 실행의 값」 수정 세대 상한 이상이면 만들지 않고 종료 코드 3. --over-cap이면 만들고, --over-cap 백로그면
  수정·재검증 행을 `백로그`로 만든다. 상한에 닿지 않았는데 --over-cap을 주면 종료 코드 3.
- 본 task 하나(등록표 `ONE_MAIN_CHILD_KINDS`의 부모, 지금은 질문 task. 1.4.0부터 시작한 부모만): 바로 도는 행(백로그·고르지 않은 안 밖)과 그 부모가
  이미 낸 본 task(보류·백로그로 닫힌 것 밖)를 더해 둘 이상이면 거부(종료 코드 3). 안을 바꿔 다시 불러도 같다. 시작 task가 다른
  부분은 `- option:`으로 묶어 한 부분만 만들고 나머지는 그 안의 `[백로그]` 행으로 둔다.
- 갈림길(본 task 하나인 부모가 낸 `- option:` 행): 묶음은 하나만, --backlog-option은 받지 않는다(미룰 부분은 `[백로그]` 행).
  --option은 사람이 고른 안이어야 한다: 남긴 화면(screen-shown.md)의 `[갈림길]` 질문에 승인 기록 원문이 답한 글자가 안이고,
  그 글자의 행이 없으면 `묶음/없음`이다. 다르거나 원문에서 읽지 못하면 거부(종료 코드 3).
- 물은 행: 갈림길과 행 기준 kind의 행은 사람이 본 그대로만 만든다. 화면이 남긴 `물은 행:` 값(child_rows.asked_rows:
  선택지 행의 제목·kind·안, 행 기준 kind 행의 제목·판정 기준)이 지금의 자식 목록과 다르면 거부(종료 코드 3).
- 다시 돌리기: 이 부모 아래 같은 제목의 자식이 이미 있으면 그 행은 만들지 않고 `이미 있음` 줄을 찍는다(--replace 밖).
  끊긴 뒤 다시 돌리면 남은 행만 생긴다.
- 행 기준 kind(등록표 `ROW_CRITERIA_KINDS`)의 행: 부모가 승인(`approval_mode: 승인`)으로 `완료`된 뒤에만 만든다. 그 승인 화면이
  행의 「판정 기준」을 실어 사용자가 보고 답했다(screen.py). 그 앞이거나, 남긴 화면의 그 질문에 `예`로 답한 승인 원문이
  없으면 거부(종료 코드 3).
- `kind: change` 행의 「건드릴 파일」에 정본(spec\\·ui\\·design\\, 고친 판 revised\\) 밖 경로가 있으면 거부(코드를 고치는 변경은 fix).

종료 코드: 0 / 2 사용법(같은 옵션을 두 번 주면 2. 값은 쉼표로) / 3 거부(머리 파일을 만들지 않음)
"""
import os
import re
import sys
from datetime import datetime

import devflow_lib
import kinds
import slots
from child_rows import (BRANCH_WITHOUT_OPTIONS, OPTION_RE, asked_rows, backlog_row, main_row_problems, parse_children, parked, row_options, shown_asked_rows,   # 행 읽기(screen.py와 함께 쓴다)
                        split_list, title_key)

ONE_MAIN_CHILD = ("본 task는 하나: 바로 도는 본 task가 {}개({}) — 시작 task가 다른 부분을 한 실행에 섞지 않는다(마무리·전체 검증의 주인이 갈린다). "
                  "행에 `- option:`을 달아 이번 실행의 한 부분만 --option으로 고르고, 뒤로 미루는 부분은 그 안에 `[백로그]` 행으로 쓴다. "
                  "이미 만든 본 task를 바꾸려면 그 task를 `보류`로 닫은 뒤 만든다")
BRANCH_ONE_GROUP = "갈림길은 한 묶음만: {} — 본 task의 선택지는 묶음 하나로 쓴다(나누는 갈림길이면 부분마다 맞는 kind로 행을 쓴다)"
BRANCH_NO_BACKLOG = ("--backlog-option은 본 task의 선택지에 쓰지 않는다({}): 다른 안은 같은 요청을 받는 다른 길이라 백로그에 두면 일이 겹친다 — "
                     "뒤로 미룰 부분은 이번 실행의 안에 `[백로그]` 행으로 쓴다")
BRANCH_UNREAD = "고른 안을 승인 원문에서 읽지 못함: {} — 화면을 `screen.py … --save`로 남기고 답 원문(`1나`처럼 질문 번호와 글자)을 --record로 적은 뒤 만든다"
BRANCH_MISMATCH = "승인 원문의 답은 ({})이다 — --option {}로 넘긴다(받은 값: {})"
ROWS_CHANGED = ("물은 뒤에 선택지 행이나 판정 기준이 바뀜(남긴 화면의 값 {}, 지금 {}) — 사람이 본 행으로만 만든다. 행을 물은 때의 것으로 "
                "되돌리거나, 바꿔야 하면 다시 묻는다(`task_set.py … --status 승인대기 --unlisted \"행이 바뀌어 다시 물음\"` 뒤 `screen.py … --save`)")
ROW_CRITERIA_PARENT = "{}: 이 kind의 행은 등록표가 정한 부모에서만 만든다({}의 자식 kind가 아님)"
ALREADY_MADE = "이미 있음: {} {} — 같은 제목의 자식이 있어 만들지 않는다(머리 파일이 원천이다)"
ROW_CRITERIA_UNAPPROVED = "{}: 이 행은 판정 기준을 사용자가 받아들인 뒤에만 만든다 — 부모 {}가 승인으로 `완료`되어야 한다(지금 {}{})"
ROW_CRITERIA_UNANSWERED = "{}: 판정 기준을 받아들인 답(`예`)이 승인 원문에 없음({}) — 화면의 `[기본형 판정 기준]` 질문에 `예`로 답한 원문이 있어야 만든다"


def one_main_parent(t):
    """본 task를 하나만 내는 규칙이 걸리는 task인가. 1.4.0 앞에 시작한 것은 시작 때의 규칙으로 끝낸다."""
    return bool(t) and t.get("kind") in kinds.ONE_MAIN_CHILD_KINDS \
        and devflow_lib.version_at_least(t.get("started_version", ""), devflow_lib.RULES_V140)


def main_child_problem(tasks, parent_id, kind, title, self_id=None, by_rows=True):
    """`spawn_children.py` 밖의 길(new, 머리 키 parent, 닫힌 task 되살리기)로 본 task를 더할 수 없는 까닭. 없으면 빈 글.
    by_rows: 그 부모가 선택지 행을 냈으면 고른 안으로만 만든다(이미 만든 task를 되살릴 때는 보지 않는다)."""
    above = tasks.get(parent_id)
    if not above or above.get("kind") not in kinds.ONE_MAIN_CHILD_KINDS or kind not in kinds.KINDS[above["kind"]].children:
        return ""
    have = [i for i in main_children(tasks, above) if i != self_id] if one_main_parent(above) else []
    if have:
        return ONE_MAIN_CHILD.format(1 + len(have), ", ".join([str(title)] + ["이미 만든 " + i for i in have]))
    result_md = os.path.join(above["_dir"], "result.md")
    rows = parse_children(devflow_lib.read_text(result_md))[1] if os.path.isfile(result_md) else []
    if by_rows and any(row_options(c) for c in rows):
        return "{}는 선택지 행을 냈다 — 본 task는 `spawn_children.py … --option`으로만 만든다(승인 원문의 답과 대조한다)".format(above["id"])
    return ""


def main_children(tasks, parent):
    """부모가 이미 낸 본 task의 id: 등록표 `children` kind의 자식 가운데 돌지 않고 닫힌 것(보류·백로그) 밖.
    끝난(`완료`) 본 task도 센다(그 실행의 시작 task였다)."""
    own = kinds.KINDS[parent["kind"]].children if parent.get("kind") in kinds.KINDS else ()
    return sorted(o["id"] for o in tasks.values() if o.get("parent") == parent.get("id") and o.get("kind") in own
                  and o.get("status") not in devflow_lib.HELD_STATUSES)


def row_paths(child, appended):
    """행 「건드릴 파일」의 경로(`slots.norm_path` 꼴)에서 덧붙이기 파일을 뺀 목록."""
    paths = [slots.norm_path(p) for p in devflow_lib.touch_paths(child["body"].get("건드릴 파일", ""))]
    return [p for p in paths if p and p not in appended]


def rows_overlap(a, b, appended, dep_names):
    """두 행의 「건드릴 파일」이 겹치는가(D-38). 덧붙이기 파일을 뺀 뒤 한쪽이 비면 겹치지 않고, 의존성 목록 파일을
    건드리면 겹친다. 그 밖은 `slots.paths_overlap`이 한 쌍이라도 참이면 겹친다."""
    left, right = row_paths(a, appended), row_paths(b, appended)
    if not left or not right:
        return False
    if any(os.path.basename(p) in dep_names for p in left + right):
        return True
    return any(slots.paths_overlap(x, y) for x in left for y in right)


def contract_row(child):
    """행 「시그니처와 결정 번호」에 `[계약]`이 있는가(`devflow_lib.contract_token`과 같은 판별)."""
    return devflow_lib.contract_token({"_sections": child["body"]})


def render(tid, parent_id, child, depends, now, status="대기", generation=0):
    meta = child["meta"]
    kind = meta.get("kind", "")
    block = meta.get("block", "") or (kinds.block_of(kind) if kind in kinds.KINDS else "")
    lines = [
        "---",
        "id: " + tid,
        "kind: " + kind,
        "block: " + block,
        "title: " + child["title"],
        "status: " + status,
        "parent: " + parent_id,
        "depends_on: " + devflow_lib.format_meta_value(depends),
        "flow: " + meta.get("flow", ""),
        "difficulty: " + meta.get("difficulty", ""),
        "closes_ac: " + devflow_lib.format_meta_value(split_list(meta.get("closes_ac", ""))),
        "partial_ac: " + devflow_lib.format_meta_value(split_list(meta.get("partial_ac", ""))),
        "one_line: " + meta.get("한 줄", ""),
        "origin: ",
        "cause_task: ",
        "fix_generation: {}".format(generation),
        "commit: ",
        "running_agent: ",
        "retry: 0",
        "judge_method: ",
        "approval_mode: ",
        "n_decide: 0",
        "n_todo: 0",
        "n_notify: 0",
        "n_unverified: 0",
        "n_children: 0",
        "split_criterion: ",
        "shrunk_reason: ",
        "awaiting_answer_apply: false",
        "external_progress: ",
        "created: " + now,
        "started: ",
        "judged: ",
        "approval_requested: ",
        "approved: ",
        "---",
        "",
    ]
    for key in kinds.BODY_KEYS:
        lines.append("## " + key)
        lines.append(child["body"].get(key, "") or "(없음)")
        lines.append("")
    lines += ["## 영향받는 task와 처리", "(없음)", "", "## 넘길 이상 신호", "(없음)", "", "## 승인 기록", ""]
    return "\n".join(lines)


def choose_rows(children, chosen_raw, problems, backlog_raw=""):
    """--option으로 만들 행을 고른다. (만들 행, 고르지 않은 행, 백로그로 만들 행의 제목). --backlog-option의 안이 든 행은
    (고른 안이 함께 들지 않았으면) 만들되 백로그로 둔다."""
    groups = {}
    for c in children:
        for o in row_options(c):
            if not OPTION_RE.match(o):
                problems.append("option 값은 `묶음/안`(예 수정안/가): '{}' — {}".format(o, c["title"]))
                continue
            g, a = o.split("/", 1)
            groups.setdefault(g, set()).add(a)
    chosen = split_list(chosen_raw or "")
    later = split_list(backlog_raw or "")
    if not groups:
        if chosen or later:
            problems.append("--option·--backlog-option을 받았는데 `- option:` 키가 있는 행이 없음(옛 [안 …] 제목 행은 옵션 없이 만든다)")
        return children, [], set()
    picked = {}
    for o in chosen:
        if not OPTION_RE.match(o):
            problems.append("--option 값은 `묶음/안`: '{}'".format(o))
            continue
        g, a = o.split("/", 1)
        if g not in groups:
            problems.append("행에 없는 묶음: {}(행의 묶음: {})".format(g, ", ".join(sorted(groups))))
        elif a != "없음" and a not in groups[g]:
            problems.append("행에 없는 안: {}(묶음 {}의 안: {})".format(o, g, ", ".join(sorted(groups[g]))))
        picked.setdefault(g, set()).add(a)
    for g, a in picked.items():
        if "없음" in a and len(a) > 1:
            problems.append("묶음 {}에 `없음`과 다른 안을 함께 고름".format(g))
    shelved = {}
    for o in later:
        g, a = o.split("/", 1) if OPTION_RE.match(o) else ("", "")
        if not g or g not in groups or a not in groups[g]:
            problems.append("--backlog-option은 행에 있는 `묶음/안`: '{}'".format(o))
        elif a in picked.get(g, set()):
            problems.append("같은 안을 --option과 --backlog-option에 함께 줌: {}".format(o))
        else:
            shelved.setdefault(g, set()).add(a)
    missing = sorted(set(groups) - set(picked) - set(shelved))
    if missing:
        problems.append("고르지 않은 묶음: {} — 승인에서 고른 안을 --option {}/{{안}}으로 넘긴다(받아들임이면 {}/없음)".format(
            ", ".join(missing), missing[0], missing[0]))
    wanted = {g + "/" + a for g, s in picked.items() for a in s}
    parked_opts = {g + "/" + a for g, s in shelved.items() for a in s}
    keep = [c for c in children if not row_options(c) or (wanted | parked_opts) & set(row_options(c))]
    backlog = {c["title"] for c in keep if row_options(c) and not wanted & set(row_options(c))}
    return keep, [c for c in children if c not in keep], backlog


def pair_rows(tasks, parent_id, rows, problems):
    """A5 --replace: 행마다 제목과 flow가 함께 같은 기존 task(부모 자신 제외). {제목: task}."""
    pairs = {}
    for c in rows:
        flow = c["meta"].get("flow", "")
        found = [t for t in tasks.values() if t["id"] != parent_id and str(t.get("title", "")).strip() == c["title"]
                 and str(t.get("flow", "") or "").strip() == flow]
        if len(found) > 1:
            problems.append("짝이 둘 이상({}): {} — 제목을 겹치지 않게 고쳐 다시 쓴다".format(
                ", ".join(t["id"] for t in found), c["title"]))
        elif found:
            t = found[0]
            if t.get("status") != "대기":
                problems.append("시작한 task {}({}): {} — 끝난 task 규칙으로(SKILL.md 5절 「변경 task를 만들 때」)".format(
                    t["id"], t.get("status"), c["title"]))
            elif t["_sections"].get("판정 기준 정정", "").strip():
                problems.append("판정 기준 정정 기록이 있는 task {}: {} — 정정을 확인한 뒤 손으로".format(t["id"], c["title"]))
            else:
                pairs[c["title"]] = t
    return pairs


def replace_task(t, child, depends, dry):
    """짝이 된 대기 task의 머리 파일에서 행이 정하는 것만 바꾼다(id·parent·created·status·승인 기록은 그대로)."""
    meta = child["meta"]
    doc = devflow_lib.Doc(t["_path"])
    doc.set("depends_on", depends)
    doc.set("difficulty", meta.get("difficulty", ""))
    doc.set("closes_ac", split_list(meta.get("closes_ac", "")))
    doc.set("partial_ac", split_list(meta.get("partial_ac", "")))
    doc.set("one_line", meta.get("한 줄", ""))
    for key in kinds.BODY_KEYS:
        doc.set_section(key, child["body"].get(key, "") or "(없음)", before=["영향받는 task와 처리", "넘길 이상 신호", "승인 기록"])
    if not dry:
        doc.save()
        # 만들 때의 판정 기준을 새 행으로(시작 전이라 기록 점검 R2의 비교 기준을 바꾼다)
        devflow_lib.write_text(os.path.join(t["_dir"], "criteria.orig.md"), (child["body"].get("판정 기준", "") or "(없음)") + "\n")


def screen_ac_problem(child, entries):
    """화면 id가 붙은 인수 기준을 `closes_ac`에 둔 구현 행이 fe-implementation이 아니면 그 문제 줄(설계 A-15)."""
    kind = child["meta"].get("kind")
    if kind not in kinds.IMPLEMENT_KINDS or kind == "fe-implementation":
        return ""
    hits = ["{}({})".format(n, ", ".join(sorted(entries[n][1])))
            for n in split_list(child["meta"].get("closes_ac", "")) if n in entries and entries[n][1]]
    if not hits:
        return ""
    return "화면 id가 붙은 인수 기준 {}을 닫는 행은 fe-implementation: {}".format(", ".join(hits), child["title"])


def domain_criteria(child, entries, screen_paths):
    """행에 넣을 영역 판정 문장(설계 A-9, A-16). 수정 행은 인수 기준의 화면 id·`[계약]`·화면 경로, 화면 구현이 아닌
    구현 행은 화면 경로만 본다."""
    kind = child["meta"].get("kind")
    out = []
    if kind == "fix":
        meta, body = child["meta"], child["body"]
        numbers = split_list(meta.get("closes_ac", "")) + split_list(meta.get("partial_ac", "")) \
            + devflow_lib.AC_ANY_RE.findall(body.get("범위", ""))
        for n in dict.fromkeys(numbers):
            if n in entries and entries[n][1]:
                bundle, screens = entries[n]
                out.append(devflow_lib.DOMAIN_CRITERIA["화면"].format(**{
                    "묶음": bundle, "화면 id": ", ".join(sorted(screens)), "번호": n}))
        if "[계약]" in body.get("시그니처와 결정 번호", ""):
            out.append(devflow_lib.DOMAIN_CRITERIA["계약"])
    elif kind not in kinds.IMPLEMENT_KINDS or kind == "fe-implementation":
        return out
    touched = [p for p in devflow_lib.touch_paths(child["body"].get("건드릴 파일", ""))
               if devflow_lib.path_in_list(p, screen_paths)]
    if touched:
        out.append(devflow_lib.DOMAIN_CRITERIA["화면 경로"].format(경로=", ".join(touched)))
    return out


def add_criteria(text, lines):
    """「판정 기준」 끝에 주입 머리 줄과 문장을 붙인다. 앞 기준이 번호 목록이면 번호를 이어 매기고, 아니면 `- `로 단다."""
    numbers = [int(m.group(1)) for m in re.finditer(r"^(\d+)\.\s", text or "", re.M)]
    start = max(numbers, default=0)
    items = ["{}. {}".format(start + i, s) if start else "- " + s for i, s in enumerate(lines, 1)]
    return "\n".join([(text or "").rstrip(), devflow_lib.DOMAIN_CRITERIA_HEAD] + items).lstrip("\n")


def is_docs_row(child, docs_paths):
    """「건드릴 파일」의 경로가 모두 문서 경로 목록에 드는 행(문서 목록이 비었거나 경로가 없으면 아님, 설계 A-13)."""
    paths = devflow_lib.touch_paths(child["body"].get("건드릴 파일", ""))
    return bool(docs_paths and paths and all(devflow_lib.path_in_list(p, docs_paths) for p in paths))


def find_loop(graph, starts):
    """starts에서 의존을 따라가 고리가 있으면 그 경로(없으면 [])."""
    state = {}

    def visit(n, path):
        if state.get(n) == 1:
            return path[path.index(n):] + [n]
        if state.get(n) == 2 or n not in graph:
            return []
        state[n] = 1
        for d in graph[n]:
            hit = visit(d, path + [n])
            if hit:
                return hit
        state[n] = 2
        return []
    for s in starts:
        hit = visit(s, [])
        if hit:
            return hit
    return []


def main(argv):
    devflow_lib.utf8_stdout()
    if len(argv) < 3 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    run_dir, parent_id = argv[1], argv[2]
    twice = [f for f in ("--option", "--backlog-option", "--depends-on", "--now", "--over-cap") if argv.count(f) > 1]
    if twice:
        # 두 번 주면 뒤 것이 조용히 버려진다. 값은 쉼표로 한 번에
        print("같은 옵션을 두 번 줌: {} — 값은 쉼표로 이어 한 번에 준다".format(", ".join(twice)))
        return 2
    dry = "--dry-run" in argv
    replace = "--replace" in argv

    def opt(name):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else ""
    common_dep = split_list(opt("--depends-on"))
    now = opt("--now") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    over_cap = None
    if "--over-cap" in argv:
        over_cap = "백로그" if opt("--over-cap") == "백로그" else "만듦"

    tasks = devflow_lib.load_tasks(run_dir)
    if parent_id not in tasks:
        print("부모 task를 찾지 못함: " + parent_id)
        return 2
    parent = tasks[parent_id]
    result_md = os.path.join(parent["_dir"], "result.md")
    if not os.path.isfile(result_md):
        print("부모의 result.md가 없음: " + result_md)
        return 2
    criterion, children = parse_children(devflow_lib.read_text(result_md))
    if criterion is None:
        print("「자식 목록」 절이 없음")
        return 2
    if not children:
        print("자식 0개 (나눈 기준: {})".format(criterion or "-"))
        return 0

    problems = []
    rows, skipped, shelved = choose_rows(children, opt("--option") if "--option" in argv else "", problems,
                                         opt("--backlog-option") if "--backlog-option" in argv else "")

    def idle(c):   # 바로 돌지 않는 행: [백로그]·옛 [안 …] 행과 --backlog-option으로 백로그에 둘 행
        return parked(c) or c["title"] in shelved
    # 다시 돌려도 둘이 되지 않는다: 이 부모 아래 같은 제목의 자식이 있으면 그 행은 건너뛴다(끊긴 뒤 이어 만들 때도 같다)
    # 제목은 머리 파일이 되읽는 꼴로 견준다(대괄호로 싸인 제목, ` #`가 든 제목)
    made_keys = {} if replace else {str(o.get("title", "")): o["id"] for o in tasks.values() if o.get("parent") == parent_id}
    made = {c["title"]: made_keys[title_key(c["title"])] for c in rows if title_key(c["title"]) in made_keys}
    already = [c for c in rows if c["title"] in made]
    listed = rows   # 목록의 차례 그대로(이미 만든 행 포함). 같은 흐름 코드 행의 자동 의존이 이 차례를 본다
    rows = [c for c in rows if c["title"] not in made]
    one_main = one_main_parent(parent)
    shown_path = os.path.join(parent["_dir"], "screen-shown.md")
    seen = shown_asked_rows(devflow_lib.read_text(shown_path)) if os.path.isfile(shown_path) else None
    groups = {}
    for c in children:
        for o in row_options(c):
            if OPTION_RE.match(o):
                groups.setdefault(o.split("/", 1)[0], set()).add(o.split("/", 1)[1])
    if parent.get("kind") in kinds.ONE_MAIN_CHILD_KINDS and groups:   # 갈림길은 새로 생긴 꼴이라 시작 판본을 가리지 않는다
        # 갈림길: 사람이 고른 안으로만 만든다. 남긴 화면의 `[갈림길]` 질문에 답한 글자가 곧 안이고, 그 글자의 행이 없으면 `없음`이다
        import screen
        got = split_list(opt("--option")) if "--option" in argv else []
        if len(groups) > 1:
            problems.append(BRANCH_ONE_GROUP.format(", ".join(sorted(groups))))
        elif "--backlog-option" in argv:
            problems.append(BRANCH_NO_BACKLOG.format(opt("--backlog-option")))
        else:
            letter, why = screen.branch_answer(parent)
            group = next(iter(groups))
            want = "{}/{}".format(group, letter if letter in groups[group] else "없음")
            if letter is None:
                problems.append(BRANCH_UNREAD.format(why))
            elif got != [want]:
                problems.append(BRANCH_MISMATCH.format(letter, want, ", ".join(got) or "없음"))
            elif seen != asked_rows(children):
                problems.append(ROWS_CHANGED.format(seen or "없음", asked_rows(children)))
    elif parent.get("kind") in kinds.ONE_MAIN_CHILD_KINDS:
        # 안 없는 행뿐인데 `[갈림길]` 질문이 있으면 답과 상관없이 그 행이 생긴다(넘길 때의 점검과 같은 것을 다시 본다)
        cell = devflow_lib.sections(devflow_lib.sections(devflow_lib.read_text(result_md), level=2).get("승인 화면", ""), level=3)
        problems.extend(p for p in main_row_problems(children, cell.get("정해 주실 것", ""), count=False) if p == BRANCH_WITHOUT_OPTIONS)
    # 옛 `[안 …]` 제목 행은 option 키가 없으면 전부 `대기`로 생기므로 바로 도는 행으로 센다
    live = [c["title"] for c in rows if not (backlog_row(c) or c["title"] in shelved)]
    if one_main:
        have = ["이미 만든 " + i for i in main_children(tasks, parent)] if live else []
        if len(live) + len(have) > 1:
            problems.append(ONE_MAIN_CHILD.format(len(live) + len(have), ", ".join(live + have)))
    # 지점은 메인이 고르므로(approval.md) approval_mode가 비어도 된다. 알림으로 지나간 것만 아니면 되고, 답 `예`는 아래에서 읽는다
    approved = parent.get("status") == kinds.DONE and str(parent.get("approval_mode", "")).strip() != "알림"
    for c in rows:
        if c["meta"].get("kind") in kinds.ROW_CRITERIA_KINDS \
                and not (parent.get("kind") in kinds.KINDS and c["meta"]["kind"] in kinds.KINDS[parent["kind"]].children):
            problems.append(ROW_CRITERIA_PARENT.format(c["title"], parent.get("kind")))
        elif c["meta"].get("kind") in kinds.ROW_CRITERIA_KINDS and not approved:
            mode = str(parent.get("approval_mode", "")).strip()
            problems.append(ROW_CRITERIA_UNAPPROVED.format(c["title"], parent_id, parent.get("status", ""), ", " + mode if mode else ""))
        elif c["meta"].get("kind") in kinds.ROW_CRITERIA_KINDS:
            import screen
            said, why = screen.row_criteria_answer(parent, c["title"])
            if said != "예":
                problems.append(ROW_CRITERIA_UNANSWERED.format(c["title"], "답: " + said if said else why))
            elif seen != asked_rows(children) and ROWS_CHANGED.format(seen or "없음", asked_rows(children)) not in problems:
                problems.append(ROWS_CHANGED.format(seen or "없음", asked_rows(children)))
    if replace and parent.get("kind") != "change":
        problems.append("--replace는 변경 task의 자식 목록에만({}는 {})".format(parent_id, parent.get("kind")))
    pairs = pair_rows(tasks, parent_id, rows, problems) if replace else {}
    number = devflow_lib.next_task_number(tasks)
    ids = {}
    for c in rows:
        if c["title"] in pairs:
            ids[c["title"]] = pairs[c["title"]]["id"]
        else:
            ids[c["title"]] = "T{:03d}".format(number)
            number += 1
    ids.update({c["title"]: made[c["title"]] for c in already})   # 뒤 행이 이미 만든 형제를 제목으로 가리킬 수 있다
    for c in rows:
        kind = c["meta"].get("kind")
        if not kind:
            problems.append("kind 없음: " + c["title"])
        if kind not in kinds.KINDS:
            problems.append("모르는 kind '{}': {}".format(kind, c["title"]))
        for key in ("범위", "판정 기준"):
            if not c["body"].get(key):
                problems.append("「{}」 없음: {}".format(key, c["title"]))
        if kind in kinds.TOUCH_FILES_KINDS and not c["body"].get("건드릴 파일"):
            problems.append("「건드릴 파일」 없음(코드 task): " + c["title"])
        if kind in kinds.AUTO_DEPEND_KINDS and not c["title"].lstrip().startswith("[백로그]") \
                and devflow_lib.flow_name_problem(run_dir, c["meta"].get("flow", "")):
            problems.append(devflow_lib.flow_name_problem(run_dir, c["meta"].get("flow", "")) + ": " + c["title"])
        if c["title"] in pairs and pairs[c["title"]].get("kind") != kind:
            problems.append("짝 {}의 kind({})가 행의 kind({})와 다름: {} — 새 task로 만들고 옛 것은 보류한다".format(
                pairs[c["title"]]["id"], pairs[c["title"]].get("kind"), kind, c["title"]))
        if kind == "change":
            for line in devflow_lib.touch_format_problems(c["body"].get("건드릴 파일", "")):
                problems.append("change 행의 「건드릴 파일」은 한 줄에 한 경로를 `- `로: '{}' — {}".format(line, c["title"]))
            bad = devflow_lib.outside_canon(devflow_lib.touch_paths(c["body"].get("건드릴 파일", "")), run_dir)
            if bad:
                problems.append("change 행의 「건드릴 파일」에 정본 밖 경로({}): {} — 코드를 고치는 변경은 kind: fix".format(
                    ", ".join(bad), c["title"]))
    # 영역 규칙은 부모가 1.1.0부터 시작한 task일 때만(진행 중인 옛 task는 시작 때의 규칙으로 끝낸다)
    domain = devflow_lib.uses_domain_rules(parent)
    entries, paths = {}, devflow_lib.project_paths(run_dir) if domain else {}
    if domain:
        entries, warnings = devflow_lib.ac_spec_entries(run_dir)
        for w in warnings:
            print(w)
        for c in rows:
            hit = screen_ac_problem(c, entries)
            if hit:
                problems.append(hit)
    if problems:
        print("자식 목록의 형식 문제 {}건. 머리 파일을 만들지 않았다.".format(len(problems)))
        for p in problems:
            print("- " + p)
        return 3

    # 수정 세대. 재검증이 낸 수정이 상한에 닿으면 만들지 않는다(screen.py가 재검증 화면 「정해 주실 것」에 올린다)
    generation = devflow_lib.child_fix_generation(tasks, parent)
    cap = devflow_lib.fix_cap(run_dir)
    live_fixes = [c for c in rows if c["meta"].get("kind") == "fix" and not idle(c)]
    if over_cap and (generation is None or generation < cap or not live_fixes):
        print("--over-cap은 수정 세대 상한에 닿은 재검증에만(이 부모의 수정 세대 {}, 상한 {}). 머리 파일을 만들지 않았다.".format(
            "-" if generation is None else generation, cap))
        return 3
    if generation is not None and live_fixes and generation >= cap and over_cap is None:
        print("수정 세대 상한({})에 닿음: 이 재검증의 수정 {}건이 세대 {}. 머리 파일을 만들지 않았다.".format(
            cap, len(live_fixes), generation))
        print("- 승인 화면에서 고른 답으로: (가) 그대로 만들기 → --over-cap / (나) 받아들이고 백로그로 → --over-cap 백로그"
              " / (다) 설계 변경 task로 → 이 자식은 만들지 않고 변경 task를 만든다")
        return 3

    skipped_titles = {c["title"] for c in skipped}
    last_code_in_flow = {}
    # 1.3.1부터 시작한 부모는 바로 앞 코드 행 대신 겹치는 앞 코드 행과 [계약] 앞 행에 자동 의존한다(D-36, D-39)
    narrow = devflow_lib.version_at_least(parent.get("started_version", ""), devflow_lib.RULES_V131)
    appended, dep_names = (slots.append_files(run_dir), slots.dep_files(run_dir)) if narrow else (set(), set())
    code_in_flow = {}   # 흐름 → 이 목록의 앞 코드 행 [(id, 행)]
    plan = []
    notes = {}   # 출력 줄 끝에 붙일 영역 규칙 표시
    for c in listed:
        tid = ids[c["title"]]
        if c["title"] in made:
            # 이미 만든 행: 다시 만들지 않되, 뒤 코드 행이 기댈 "앞 코드 행"으로는 센다(닫아 둔 것은 빼고)
            if c["meta"].get("kind") in kinds.AUTO_DEPEND_KINDS and c["meta"].get("flow", "") and not idle(c) \
                    and tasks[tid].get("status") not in devflow_lib.HELD_STATUSES \
                    and not (domain and is_docs_row(c, paths["문서"])):
                last_code_in_flow[c["meta"]["flow"]] = tid
                code_in_flow.setdefault(c["meta"]["flow"], []).append((tid, c))
            continue
        depends = []
        for dep in split_list(c["meta"].get("depends_on", "")):
            if dep in skipped_titles or (dep in shelved and not idle(c)):
                # 만들지 않는 행과, 일반 행이 백로그로 둔 행에 건 의존은 뺀다(백로그는 끝으로 세지만 기다릴 것이 아님)
                print("의존 뺌({}): {} → {}".format("백로그로 둔 안의 행" if dep in shelved else "고르지 않은 안의 행", c["title"], dep))
            elif dep in ids:
                depends.append(ids[dep])
            elif re.match(r"T\d+$", dep) and dep in tasks:
                depends.append(dep)
            elif replace and len([t for t in tasks.values() if str(t.get("title", "")).strip() == dep]) == 1:
                # 변경 task는 바뀐 행만 다시 쓰므로 바뀌지 않은 형제는 제목으로 가리킨다
                depends.append(next(t["id"] for t in tasks.values() if str(t.get("title", "")).strip() == dep))
            else:
                problems.append("의존하는 task를 찾지 못함 '{}': {}".format(dep, c["title"]))
        kind = c["meta"].get("kind")
        flow = c["meta"].get("flow", "")
        added = domain_criteria(c, entries, paths["화면"]) if domain else []
        if added:
            # 머리 파일과 criteria.orig.md가 같은 글을 받는다(판정자는 머리 파일 기준으로만 실패를 낸다)
            c["body"]["판정 기준"] = add_criteria(c["body"].get("판정 기준", ""), added)
            notes[tid] = " 영역 판정 {}줄".format(len(added))
        # 문서 행은 같은 흐름 앞 코드 행을 기다리지 않고, 뒤 코드 행의 "앞 코드 행"으로도 세지 않는다
        docs = domain and kind in kinds.AUTO_DEPEND_KINDS and is_docs_row(c, paths["문서"])
        if docs:
            notes[tid] = notes.get(tid, "") + " 문서 행(자동 의존 없음)"
        # 백로그 행과 옛 [안 …] 행은 바로 돌지 않으므로 코드 차례에 끼우지 않는다
        # (끼우면 그 뒤의 진짜 task가 영영 시작하지 못한다. 2026-10-06 마른 시험에서 재현). 고른 안의 행은 일반 행이다
        if kind in kinds.AUTO_DEPEND_KINDS and flow and not idle(c) and not docs:
            prev = last_code_in_flow.get(flow)
            if prev is None and c["title"] in pairs:
                # 바꾸는 행이 이 목록에서 그 흐름의 첫 코드 행이면 원래의 자동 의존(같은 흐름 앞 코드 task)을 둔다
                old = pairs[c["title"]]
                prev = next((d for d in old.get("depends_on", []) if d in tasks and d not in ids.values()
                             and tasks[d].get("flow") == flow and tasks[d].get("kind") in kinds.AUTO_DEPEND_KINDS), None)
            auto = [prev] if prev else []
            if narrow and flow in last_code_in_flow:
                # 1.3.1부터: 이 목록의 앞 코드 행 가운데 「건드릴 파일」이 겹치는 행 모두와 [계약] 행 모두(D-36).
                # 이 목록 밖 기존 task와는 겹침을 보지 않는다(D-40. 그 순서는 설계가 행의 depends_on에 적는다)
                auto = [e for e, ec in code_in_flow[flow] if rows_overlap(c, ec, appended, dep_names) or contract_row(ec)]
            for dep in auto:
                if dep not in depends:
                    depends.append(dep)
            last_code_in_flow[flow] = tid
            code_in_flow.setdefault(flow, []).append((tid, c))
        for dep in common_dep:
            if dep not in depends:
                depends.append(dep)
        if c["title"] in pairs:
            # 바꾸는 task가 의존하던 아직 끝나지 않은 다른 변경 task는 남긴다. 지우면 그 승인 전에 시작할 수 있다
            #. 그 밖의 의존은 행과 같은 흐름 차례가 정한다(되살리면 고리가 생긴다)
            for dep in pairs[c["title"]].get("depends_on", []):
                if dep not in depends and dep in tasks and tasks[dep].get("kind") == "change" \
                        and not devflow_lib.dependency_done(tasks[dep]) and dep != parent_id:
                    depends.append(dep)
        status = "대기"
        if c["title"].lstrip().startswith("[백로그]") or c["title"] in shelved:
            status = "백로그"
        elif over_cap == "백로그" and generation is not None and kind in ("fix", "reverify"):
            status = "백로그"
        gen = generation if (generation is not None and kind == "fix") else 0
        plan.append((tid, c, depends, status, gen))
    graph = {t: list(o.get("depends_on", [])) for t, o in tasks.items()}
    graph.update({tid: depends for tid, c, depends, status, gen in plan})
    loop = find_loop(graph, [tid for tid, *_ in plan])
    if loop:
        problems.append("새 의존이 고리를 만듦: {} — 행의 depends_on을 고친다".format(" → ".join(loop)))
    if problems:
        print("의존 문제 {}건. 머리 파일을 만들지 않았다.".format(len(problems)))
        for p in problems:
            print("- " + p)
        return 3

    print("나눈 기준: {}".format(criterion or "(적히지 않음)"))
    for c in skipped:
        print("고르지 않은 안의 행(만들지 않음): {} [{}]".format(c["title"], c["meta"].get("option", "")))
    for c in already:
        print(ALREADY_MADE.format(made[c["title"]], c["title"]))
    tail = " (dry-run)" if dry else ""
    for tid, c, depends, status, gen in plan:
        head = "{} {} [{}] 흐름={} 의존={}".format(tid, c["title"], c["meta"].get("kind"),
                                                c["meta"].get("flow", "") or "-", ",".join(depends) or "-")
        if status != "대기" and c["title"] not in pairs:
            head += " 상태=" + status
        if gen:
            head += " 수정 세대={}".format(gen)
        head += notes.get(tid, "")
        if c["title"] in pairs:
            old = pairs[c["title"]]
            change = "" if list(old.get("depends_on", [])) == depends else " (의존 {} → {})".format(
                devflow_lib.format_meta_value(old.get("depends_on", [])), devflow_lib.format_meta_value(depends))
            print(head + " — 기존 task를 바꿈" + change + tail)
            if status != "대기":
                print("  {}는 대기 그대로 둠 — 행이 백로그면 `task_set.py … {} --status 백로그 --record`로".format(old["id"], old["id"]))
            replace_task(old, c, depends, dry)
            continue
        print(head + (" — 새 task" if replace else "") + tail)
        if not dry:
            path = os.path.join(run_dir, "tasks", tid, "task.md")
            devflow_lib.write_text(path, render(tid, parent_id, c, depends, now, status, gen))
            # 만들 때의 판정 기준을 남긴다. 기록 점검(devflow_lib.record_check R2)이 손으로 고친 판정 기준을 이것과 비교한다
            devflow_lib.write_text(os.path.join(run_dir, "tasks", tid, "criteria.orig.md"),
                             (c["body"].get("판정 기준", "") or "(없음)") + "\n")
    if replace:
        parents = {t.get("parent") for t in pairs.values() if t.get("parent")}
        paired = {t["id"] for t in pairs.values()}
        left = [t for t in tasks.values() if t.get("parent") in parents and t["id"] not in paired
                and t.get("status") == "대기"]
        for t in left:
            print("짝 없는 기존 task(그대로 둠): {} {} [{}] — 바뀐 행의 옛 제목이면 메인이 보류할지 정한다".format(
                t["id"], t.get("title", ""), t.get("kind", "")))
        for c in rows:
            if c["title"] in pairs:
                continue
            for t in tasks.values():
                if str(t.get("title", "")).strip() == c["title"] and t["id"] != parent_id:
                    print("제목은 같고 흐름이 다른 기존 task(짝짓지 않음): {} [{}] 흐름={} 상태 {} — 옛 것이면 메인이 보류할지 정한다".format(
                        t["id"], t.get("kind"), t.get("flow") or "-", t.get("status")))
        if not pairs:
            print("짝 0 — 모든 행을 새 task로 만들었다(제목과 flow가 같아야 짝이 된다)")
    old_alt = [tid for tid, c, *_ in plan if parked(c) and not c["title"].lstrip().startswith("[백로그]")]
    if old_alt:
        print("옛 [안 …] 행(option 키 없음) {}: 대기로 만들었다. 고르지 않은 안은 `task_set.py … --status 백로그`(백로그로 남김)나 "
              "`--status 보류 --reason …`으로 닫는다(SKILL.md 4절)".format(", ".join(old_alt)))
    # 새 흐름의 첫 코드 task 행이면 flow.md(폴더 없음, role, round)를 함께 만든다. 가드가 폴더 전에 그 흐름을 센다
    for tid, c, depends, status, gen in plan:
        flow = c["meta"].get("flow", "")
        if c["meta"].get("kind") in kinds.AUTO_DEPEND_KINDS and flow and not idle(c) and status == "대기":
            if dry:
                if not os.path.isfile(os.path.join(run_dir, "flows", flow, "flow.md")):
                    print("flow.md 만들 것: flows/{}/flow.md (dry-run)".format(flow))
            elif devflow_lib.ensure_flow_md(run_dir, flow):
                print("flow.md 만듦: flows/{}/flow.md(폴더 없음, role {})".format(flow, devflow_lib.flow_role(flow)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
