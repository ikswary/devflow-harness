"""기본형 문서 task(`generic-doc`): 등록표의 다른 kind로 받을 수 없는 일을 문서 하나로 낸다.

- 질문 task의 자식으로만 생기고 자식이 없다. 결과는 늘 묻는다(알림으로 지나가지 않는다).
- 완료 기준은 kind 정의가 아니라 행의 「판정 기준」이다. 그래서 그 행을 낸 task의 승인 화면 「정해 주실 것」에
  스크립트가 기준을 그대로 싣는다(작성자가 빠뜨려도 사람이 기준을 보고 승인한다).
"""
import kinds
import screen
from conftest import run_script
from test_boundary_report import V130, judged, result

ROW = ("\n## 자식 목록\n\n### 자식: 시험이 느린 곳 조사\n- kind: generic-doc\n\n#### 범위\n전체 시험이 느린 곳. 코드는 고치지 않는다.\n\n"
       "#### 판정 기준\n1. 느린 곳 상위 목록마다 잰 시간과 잰 명령이 있다\n2. 저장소 변경이 없다\n")
OTHER = ("\n## 자식 목록\n\n### 자식: 설계\n- kind: design\n\n#### 범위\n요청 원문\n\n#### 판정 기준\n1. 자체 검증\n")


def asked(run_dir, answer):
    """질문 task를 실제 길로 묻고 답을 적는다(화면 저장 → 승인 기록 → 완료)."""
    run_dir.task("T001", "질문", kind="question", block="질문", status="승인대기", **V130)
    run_dir.result("T001", result() + ROW)
    judged(run_dir)
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    p = run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "승인|승인|" + answer)
    assert p.returncode == 0, p.output


def test_generic_doc_is_a_leaf_under_the_question_task():
    k = kinds.KINDS["generic-doc"]
    assert ("question", "generic-doc") in kinds.EDGES
    assert [p for p, c in kinds.EDGES if c == "generic-doc"] == ["question"]
    assert k.children == () and k.read_judge == "always" and k.run_judge == "never"
    assert not (k.writes_code_dir or k.writes_canon or k.commit_required or k.auto_depends_in_flow)
    assert k.boundary == "report" and k.review == "approach" and "generic-doc" in kinds.DECIDES
    assert "generic-doc" in kinds.ROW_CRITERIA_KINDS


def test_generic_doc_result_is_always_asked(run_dir):
    run_dir.task("T001", "시험이 느린 곳 조사", kind="generic-doc", block=kinds.KINDS["generic-doc"].block, status="자체검증", **V130)
    run_dir.result("T001", result())
    judged(run_dir)
    ok, why = screen.notify_status(str(run_dir.path), "T001")
    assert ok is False, why
    p = run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "알림|지나감|")
    assert p.returncode == 3 and run_dir.tasks()["T001"]["status"] == "자체검증", p.output


def test_parent_screen_carries_the_row_criteria_and_asks(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result() + ROW)
    judged(run_dir)
    b = screen.build(str(run_dir.path), "T001")
    decide = b["screen"]["정해 주실 것"]
    assert "[기본형 판정 기준] 시험이 느린 곳 조사" in decide
    assert "느린 곳 상위 목록마다 잰 시간과 잰 명령이 있다" in decide and "저장소 변경이 없다" in decide
    assert b["counts"]["n_decide"] == 1 and b["notify_ok"] is False


def test_parent_screen_is_unchanged_without_a_generic_row(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result() + OTHER)
    judged(run_dir)
    b = screen.build(str(run_dir.path), "T001")
    assert "기본형 판정 기준" not in b["screen"]["정해 주실 것"]
    assert b["counts"]["n_decide"] == 0 and b["notify_ok"] is True


def test_generic_row_spawns_with_its_criteria(run_dir):
    asked(run_dir, "1 예, 진행")
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0, p.output
    child = run_dir.tasks()["T002"]
    assert child["kind"] == "generic-doc" and child["parent"] == "T001"
    assert "잰 시간과 잰 명령" in child["_sections"]["판정 기준"]


def test_generic_task_is_not_made_directly(run_dir, tmp_path):
    # 직접 만들면 사용자가 판정 기준을 보지 않은 채 돈다
    body = tmp_path / "body.md"
    body.write_text("## 범위\n조사\n\n## 판정 기준\n1. 근거가 있다\n", encoding="utf-8")
    p = run_script("task_set", run_dir.path, "new", "--kind", "generic-doc", "--title", "조사", "--body-from", str(body))
    assert p.returncode == 3 and "spawn_children.py" in p.output, p.output
    assert run_dir.tasks() == {}


def test_generic_row_waits_for_the_approval_of_the_task_that_wrote_it(run_dir):
    for status, extra in (("자체검증", {}), ("승인대기", {}), ("완료", {"approval_mode": "알림"})):
        run_dir.task("T001", "질문", kind="question", block="질문", status=status, **extra, **V130)
        run_dir.result("T001", result() + ROW)
        p = run_script("spawn_children", run_dir.path, "T001")
        assert p.returncode == 3 and "판정 기준을 사용자가 받아들인 뒤" in p.output, (status, p.output)
        assert list(run_dir.tasks()) == ["T001"]


def test_empty_row_criteria_are_shown_as_missing(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result() + ROW.split("#### 판정 기준")[0] + "#### 판정 기준\n\n")
    judged(run_dir)
    decide = screen.build(str(run_dir.path), "T001")["screen"]["정해 주실 것"]
    assert "기준이 적히지 않았습니다" in decide and "이 기준으로 진행할지" not in decide, decide


def test_writer_agents_point_to_the_generic_module():
    from conftest import ROOT
    for role in kinds.KINDS["generic-doc"].writers:
        text = (ROOT / "agents" / (role + ".md")).read_text(encoding="utf-8")
        assert "- `generic-doc` → `references/kinds/generic-doc.md`" in text, role


def test_run_end_does_not_wait_for_a_wrap_up_that_a_report_only_run_never_makes():
    from conftest import ROOT
    text = (ROOT / "references" / "main" / "run-end.md").read_text(encoding="utf-8")
    assert "코드·정본을 고치지 않는 task만 돈 실행" in text


def test_generic_row_is_not_made_when_the_criteria_were_refused(run_dir):
    asked(run_dir, "1 아니오, 진행")
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "받아들인 답" in p.output and "아니오" in p.output, p.output
    assert list(run_dir.tasks()) == ["T001"]


def test_generic_row_is_not_made_without_a_recorded_answer(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", approval_mode="승인", **V130)
    run_dir.result("T001", result() + ROW)
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "받아들인 답" in p.output, p.output
    assert list(run_dir.tasks()) == ["T001"]


def test_delegation_never_accepts_the_row_criteria_for_the_person(run_dir):
    import test_delegation as td
    td.make(run_dir, tid="T001", kind="question", values="L1~L3")
    run_dir.result("T001", td.result() + ROW)
    g = td.gate(run_dir, "T001")
    assert g["closable"] is False and "사람이 고르는 질문" in g["why"], g


def test_two_generic_rows_with_a_shared_title_prefix_are_told_apart(run_dir):
    two = ROW + ROW.split("## 자식 목록\n")[1].replace("### 자식: 시험이 느린 곳 조사", "### 자식: 시험이 느린 곳 조사: 둘째")
    run_dir.task("T001", "질문", kind="question", block="질문", status="승인대기", **V130)
    run_dir.result("T001", result() + two)
    judged(run_dir)
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    assert run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "승인|승인|1 예, 2 아니오, 진행").returncode == 0
    t = run_dir.tasks()["T001"]
    assert screen.row_criteria_answer(t, "시험이 느린 곳 조사")[0] == "예"
    assert screen.row_criteria_answer(t, "시험이 느린 곳 조사: 둘째")[0] == "아니오"


# ---------------------------------------------------------------- 독립 검토에서 나온 우회

def test_criteria_changed_after_the_person_accepted_them_are_refused(run_dir):
    asked(run_dir, "1 예, 진행")
    run_dir.result("T001", result() + ROW.split("#### 판정 기준")[0] + "#### 판정 기준\n1. 보고서가 있다\n")
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "물은 뒤" in p.output, p.output
    assert list(run_dir.tasks()) == ["T001"]


def test_generic_criteria_are_amended_only_by_the_person(run_dir, tmp_path):
    asked(run_dir, "1 예, 진행")
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    new = tmp_path / "new.md"
    new.write_text("1. 보고서가 있다\n", encoding="utf-8")
    p = run_script("task_set", run_dir.path, "T002", "--amend-criteria", str(new), "--source", "작성자 이상 신호")
    assert p.returncode == 3 and "사용자 답" in p.output, p.output
    assert "잰 시간과 잰 명령" in run_dir.tasks()["T002"]["_sections"]["판정 기준"]


def test_an_approval_recorded_under_another_point_still_counts(run_dir):
    # 승인 기록의 지점은 메인이 고른다(approval.md). 사람의 답 `예`가 있으면 된다
    run_dir.task("T001", "질문", kind="question", block="질문", status="승인대기", **V130)
    run_dir.result("T001", result() + ROW)
    judged(run_dir)
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    assert run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "경계 보고|승인|1 예, 진행").returncode == 0
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0


def test_generic_row_is_made_only_under_the_parent_the_registry_names(run_dir):
    run_dir.task("T001", "설계", kind="design", block="설계", status="승인대기", **V130)
    run_dir.result("T001", result() + ROW)
    judged(run_dir)
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    assert run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "승인|승인|1 예, 진행").returncode == 0
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "등록표" in p.output, p.output


def test_a_backlogged_generic_task_starts_in_a_new_run_with_its_accepted_criteria(run_dir, tmp_path):
    import conftest
    from conftest import write
    asked(run_dir, "1 예, 진행")
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    assert run_script("task_set", run_dir.path, "T002", "--status", "백로그", "--reason", "다음 실행에서").returncode == 0
    nxt = conftest.RunDir(run_dir.path.parent / "next")
    write(nxt.path / "recon.md", "# 정찰\n")
    same, other = tmp_path / "same.md", tmp_path / "other.md"
    same.write_text("## 범위\n전체 시험이 느린 곳. 코드는 고치지 않는다.\n\n## 판정 기준\n1. 느린 곳 상위 목록마다 잰 시간과 잰 명령이 있다\n2. 저장소 변경이 없다\n", encoding="utf-8")
    other.write_text("## 범위\n조사\n\n## 판정 기준\n1. 보고서가 있다\n", encoding="utf-8")
    origin = str(run_dir.task_dir("T002"))
    p = run_script("task_set", nxt.path, "new", "--kind", "generic-doc", "--title", "시험이 느린 곳 조사", "--body-from", str(other), "--origin", origin)
    assert p.returncode == 3 and "판정 기준" in p.output, p.output
    p = run_script("task_set", nxt.path, "new", "--kind", "generic-doc", "--title", "시험이 느린 곳 조사", "--body-from", str(same), "--origin", origin)
    assert p.returncode == 0, p.output
