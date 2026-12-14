"""질문 task의 갈림길: 코드를 읽은 첫 task가 시작 행을 바로잡는다.

- 유형이 다름: 고른 행의 본 task와 다른 행의 본 task를 `- option: 시작/…`으로 묶어 내고, 메인이 고른 안만 만든다.
- 실행을 나눔: 시작 task가 다른 부분은 한 실행에 섞지 않는다(마무리·전체 검증의 주인이 갈려 끝이 깨진다). 이번 실행의
  본 task는 하나이고 나머지는 백로그 행이다. 스크립트가 질문 task의 바로 도는 자식이 둘 이상이면 거부한다.
"""
import kinds
from conftest import ROOT, run_script
from test_boundary_report import V130, result


def row(title, kind, option="", flow=""):
    keys = "- kind: {}\n".format(kind) + ("- flow: {}\n".format(flow) if flow else "") + ("- option: {}\n".format(option) if option else "")
    return "\n### 자식: {}\n{}\n#### 범위\n요청 원문\n\n#### 판정 기준\n1. 자체 검증\n".format(title, keys)


def question(run_dir, *rows):
    run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + "".join(rows))


def made(run_dir):
    return {t["title"]: (t["kind"], t["status"]) for i, t in run_dir.tasks().items() if i != "T001"}


def test_question_is_the_one_main_child_kind():
    assert kinds.ONE_MAIN_CHILD_KINDS == {"question"}


def test_two_start_tasks_in_one_run_are_refused(run_dir):
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview"), row("원인 분석 — 날짜 밀림", "root-cause", flow="dryrun"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output
    assert made(run_dir) == {}


def test_type_branch_makes_only_the_chosen_row(run_dir):
    question(run_dir, row("원인 분석 — 열이 안 나옴", "root-cause", "시작/가", flow="dryrun"), row("요구사항 개요 — 결제 수단 열", "req-overview", "시작/나"))
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/나")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {"요구사항 개요 — 결제 수단 열": ("req-overview", "대기")}


def test_start_row_without_a_question_task_makes_no_child(run_dir):
    question(run_dir, row("요구사항 개요 — dev 배포", "req-overview", "시작/가"))
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/없음")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {}


def test_split_keeps_one_part_and_shelves_the_rest(run_dir):
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview", "나눔/가"), row("원인 분석 — 날짜 밀림", "root-cause", "나눔/뒤"),
             row("설계 — 시험 정리", "design", "나눔/뒤"), row("요구사항 개요 — 요청 전체", "req-overview", "나눔/나"))
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "나눔/가", "--backlog-option", "나눔/뒤")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {"요구사항 개요 — 열 추가": ("req-overview", "대기"), "원인 분석 — 날짜 밀림": ("root-cause", "백로그"),
                             "설계 — 시험 정리": ("design", "백로그")}


def test_refusing_the_split_makes_the_single_whole_request_task(run_dir):
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview", "나눔/가"), row("원인 분석 — 날짜 밀림", "root-cause", "나눔/뒤"),
             row("요구사항 개요 — 요청 전체", "req-overview", "나눔/나"))
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "나눔/나")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {"요구사항 개요 — 요청 전체": ("req-overview", "대기")}


def test_split_with_two_parts_kept_is_refused(run_dir):
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview", "나눔/가"), row("원인 분석 — 날짜 밀림", "root-cause", "나눔/가", flow="dryrun"))
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "나눔/가")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output
    assert made(run_dir) == {}


def test_other_parents_may_still_have_several_children(run_dir):
    run_dir.task("T001", "기획", kind="brief", block="기획", status="완료", approved="2026-12-14 10:00:00", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("상세 — a", "req-detail") + row("상세 — b", "req-detail"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0 and len(made(run_dir)) == 2, p.output


def test_question_documents_name_the_option_groups_the_script_takes():
    module = (ROOT / "references" / "kinds" / "question" / "branch.md").read_text(encoding="utf-8")
    assert "references/kinds/question/branch.md" in (ROOT / "references" / "kinds" / "question.md").read_text(encoding="utf-8")
    order = (ROOT / "references" / "kinds" / "question" / "main-order.md").read_text(encoding="utf-8")
    for key in ("`- option: 시작/가`", "`- option: 시작/나`", "`- option: 나눔/가`", "`- option: 나눔/뒤`", "`- option: 나눔/나`"):
        assert key in module, key
    for call in ("--option 시작/나", "--option 시작/없음", "--option 나눔/가 --backlog-option 나눔/뒤", "--option 나눔/나"):
        assert call in order, call
