"""질문 task의 갈림길: 코드를 읽은 첫 task가 시작 행을 바로잡는다.

- 유형이 다름: 고른 행의 본 task와 다른 행의 본 task를 `- option: 시작/…`으로 묶어 내고, 메인이 고른 안만 만든다.
- 실행을 나눔: 시작 task가 다른 부분은 한 실행에 섞지 않는다(마무리·전체 검증의 주인이 갈려 끝이 깨진다). 이번 실행의
  본 task는 하나이고 나머지는 백로그 행이다. 스크립트가 질문 task의 바로 도는 자식이 둘 이상이면 거부한다.
"""
import kinds
import screen
from conftest import ROOT, run_script
from test_boundary_report import V130 as OLD, judged, result

V130 = {"started_version": "1.4.0", "rules": "2"}   # 본 task 하나는 1.4.0부터 시작한 질문 task에 건다


def row(title, kind, option="", flow=""):
    keys = "- kind: {}\n".format(kind) + ("- flow: {}\n".format(flow) if flow else "") + ("- option: {}\n".format(option) if option else "")
    return "\n### 자식: {}\n{}\n#### 범위\n요청 원문\n\n#### 판정 기준\n1. 자체 검증\n".format(title, keys)


TYPE = "- [갈림길] 없던 동작이라 새 기능입니다. (가) 버그로 그대로 / (나) 새 기능으로"
SPLIT = "- [갈림길] 요청의 두 부분이 시작하는 길이 다릅니다. (가) 열 추가만 지금, 나머지는 뒤로 / (나) 나누지 않음"


def question(run_dir, *rows, answer=None, decide=TYPE):
    """answer가 없으면 선택지 없는 질문 task(끝난 것). 있으면 실제 길로 묻고 답을 적는다(화면 저장 → 승인 기록 → 완료)."""
    if answer is None:
        run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", approval_mode="승인", **V130)
        run_dir.result("T001", result() + "\n## 자식 목록\n" + "".join(rows))
        return
    run_dir.task("T001", "질문", kind="question", block="질문", status="승인대기", **V130)
    run_dir.result("T001", result(decide=decide) + "\n## 자식 목록\n" + "".join(rows))
    judged(run_dir)
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    p = run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "승인|승인|" + answer)
    assert p.returncode == 0, p.output


BUG, FEATURE = ("원인 분석 — 열이 안 나옴", "root-cause", "시작/가", "dryrun"), ("요구사항 개요 — 결제 수단 열", "req-overview", "시작/나")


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
    question(run_dir, row(*BUG), row(*FEATURE), answer="1나, 진행")
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/나")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {"요구사항 개요 — 결제 수단 열": ("req-overview", "대기")}


def test_the_option_must_be_the_one_the_person_chose(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), answer="1가, 진행")
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/나")
    assert p.returncode == 3 and "승인 원문" in p.output and "시작/가" in p.output, p.output
    assert made(run_dir) == {}
    assert run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가").returncode == 0


def test_a_branch_without_a_recorded_answer_makes_nothing(run_dir):
    # 화면을 남기지 않았거나 승인 기록에 원문이 없으면 고른 안을 알 수 없다
    run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", approval_mode="승인", **V130)
    run_dir.result("T001", result(decide=TYPE) + "\n## 자식 목록\n" + row(*BUG) + row(*FEATURE))
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/나")
    assert p.returncode == 3 and "승인 원문" in p.output, p.output
    assert made(run_dir) == {}


def test_a_branch_takes_one_group_and_no_backlog_option(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), row("설계 — x", "design", "나눔/가"), answer="1가, 진행")
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가,나눔/없음")
    assert p.returncode == 3 and "한 묶음" in p.output, p.output


def test_the_other_start_is_not_kept_as_backlog(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), answer="1가, 진행")
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가", "--backlog-option", "시작/나")
    assert p.returncode == 3 and "--backlog-option" in p.output and "[백로그]" in p.output, p.output
    assert made(run_dir) == {}


def test_the_writer_forgetting_the_branch_item_still_asks(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row(*BUG) + row(*FEATURE))
    judged(run_dir)
    b = screen.build(str(run_dir.path), "T001")
    decide = b["screen"]["정해 주실 것"]
    assert decide.startswith("- [갈림길]") and "(가) 원인 분석 — 열이 안 나옴" in decide and "(나) 요구사항 개요 — 결제 수단 열" in decide, decide
    assert b["counts"]["n_decide"] == 1 and b["notify_ok"] is False


def test_a_written_branch_item_is_not_doubled(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result(decide=TYPE) + "\n## 자식 목록\n" + row(*BUG) + row(*FEATURE))
    judged(run_dir)
    b = screen.build(str(run_dir.path), "T001")
    assert b["screen"]["정해 주실 것"].count("[갈림길]") == 1 and b["counts"]["n_decide"] == 1


def test_start_row_without_a_question_task_makes_no_child(run_dir):
    # 옮겨 갈 행이 질문 task 없이 시작하면 (나)의 행이 없다. (나)를 고른 답은 `시작/없음`이다
    question(run_dir, row("요구사항 개요 — dev 배포", "req-overview", "시작/가"), answer="1나, 진행")
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가")
    assert p.returncode == 3 and "시작/없음" in p.output, p.output
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/없음")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {}


def test_split_keeps_one_part_and_shelves_the_rest(run_dir):
    # 미루는 부분은 `[백로그]` 행이고 이번 실행의 부분과 같은 안에 든다. 호출 하나로 끝나고 나누지 않음과 겹칠 수 없다
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview", "나눔/가"), row("[백로그] 원인 분석 — 날짜 밀림", "root-cause", "나눔/가"),
             row("[백로그] 설계 — 시험 정리", "design", "나눔/가"), row("요구사항 개요 — 요청 전체", "req-overview", "나눔/나"),
             answer="1가, 진행", decide=SPLIT)
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "나눔/가")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {"요구사항 개요 — 열 추가": ("req-overview", "대기"), "[백로그] 원인 분석 — 날짜 밀림": ("root-cause", "백로그"),
                             "[백로그] 설계 — 시험 정리": ("design", "백로그")}


def test_refusing_the_split_makes_the_single_whole_request_task(run_dir):
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview", "나눔/가"), row("[백로그] 원인 분석 — 날짜 밀림", "root-cause", "나눔/가"),
             row("요구사항 개요 — 요청 전체", "req-overview", "나눔/나"), answer="1나, 진행", decide=SPLIT)
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "나눔/나")
    assert p.returncode == 0, p.output
    assert made(run_dir) == {"요구사항 개요 — 요청 전체": ("req-overview", "대기")}


def test_split_with_two_parts_kept_is_refused(run_dir):
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview", "나눔/가"), row("원인 분석 — 날짜 밀림", "root-cause", "나눔/가", flow="dryrun"),
             answer="1가, 진행", decide=SPLIT)
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "나눔/가")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output
    assert made(run_dir) == {}


def test_a_second_call_cannot_add_another_start_task(run_dir):
    # 고른 안을 바꿔 다시 부르거나 결과를 고쳐 다시 불러도 본 task는 하나다(이미 만든 본 task를 함께 센다)
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("원인 분석 — 날짜 밀림", "root-cause", flow="dryrun"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "본 task는 하나" in p.output and "T002" in p.output, p.output
    assert made(run_dir) == {"요구사항 개요 — 열 추가": ("req-overview", "대기")}


def test_the_same_call_again_makes_nothing_new(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), answer="1가, 진행")
    assert run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가").returncode == 0
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가")
    assert p.returncode == 0 and "이미 있음" in p.output and "T002" in p.output, p.output
    assert made(run_dir) == {"원인 분석 — 열이 안 나옴": ("root-cause", "대기")}


def test_a_child_list_cut_short_is_finished_by_calling_again(run_dir):
    run_dir.task("T001", "기획", kind="brief", block="기획", status="완료", approved="2026-12-14 10:00:00", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("상세 — a", "req-detail"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("상세 — a", "req-detail") + row("상세 — b", "req-detail").replace("- kind: req-detail\n", "- kind: req-detail\n- depends_on: 상세 — a\n"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0 and "이미 있음: T002" in p.output, p.output
    kids = {t["title"]: (i, t.get("depends_on")) for i, t in run_dir.tasks().items() if i != "T001"}
    assert kids == {"상세 — a": ("T002", []), "상세 — b": ("T003", ["T002"])}, kids


def test_a_start_task_closed_without_running_makes_room_for_another(run_dir):
    question(run_dir, row("원인 분석 — 열이 안 나옴", "root-cause", flow="dryrun"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    assert run_script("task_set", run_dir.path, "T002", "--status", "보류", "--record", "보류|유형이 다름|새 기능이었다").returncode == 0
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("요구사항 개요 — 결제 수단 열", "req-overview"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0, p.output
    assert made(run_dir)["요구사항 개요 — 결제 수단 열"] == ("req-overview", "대기")


def test_new_cannot_add_a_second_start_task_under_the_question(run_dir, tmp_path):
    body = tmp_path / "body.md"
    body.write_text("## 범위\n요청 ②\n\n## 판정 기준\n1. 자체 검증\n", encoding="utf-8")
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    p = run_script("task_set", run_dir.path, "new", "--kind", "root-cause", "--title", "원인 분석 — 날짜 밀림", "--parent", "T001",
                   "--flow", "dryrun", "--body-from", str(body))
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output
    assert len(made(run_dir)) == 1


def test_new_cannot_step_around_a_branch(run_dir, tmp_path):
    # 갈림길을 올린 질문 task의 본 task는 고른 안으로만 생긴다
    body = tmp_path / "body.md"
    body.write_text("## 범위\n요청\n\n## 판정 기준\n1. 자체 검증\n", encoding="utf-8")
    question(run_dir, row(*BUG), row(*FEATURE), answer="1가, 진행")
    p = run_script("task_set", run_dir.path, "new", "--kind", "req-overview", "--title", "요구사항 개요", "--parent", "T001", "--body-from", str(body))
    assert p.returncode == 3 and "--option" in p.output, p.output
    assert made(run_dir) == {}


def test_new_may_make_the_first_start_task_under_the_question(run_dir, tmp_path):
    body = tmp_path / "body.md"
    body.write_text("## 범위\n요청\n\n## 판정 기준\n1. 자체 검증\n", encoding="utf-8")
    run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", **V130)
    p = run_script("task_set", run_dir.path, "new", "--kind", "req-overview", "--title", "요구사항 개요", "--parent", "T001", "--body-from", str(body))
    assert p.returncode == 0, p.output


def test_screen_says_only_the_chosen_rows_are_made(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result(decide="- [갈림길] 없던 동작이라 새 기능입니다. (가) 버그로 / (나) 새 기능으로") + "\n## 자식 목록\n"
                   + row("원인 분석 — 열이 안 나옴", "root-cause", "시작/가", flow="dryrun") + row("요구사항 개요 — 결제 수단 열", "req-overview", "시작/나"))
    judged(run_dir)
    out = run_script("screen", run_dir.path, "T001").output
    assert "다음  2개 일을 만듭니다" not in out, out
    # 글자마다 무엇이 생기는지를 스크립트가 행에서 읽어 보인다(작성자의 질문 글이 행과 어긋나도 사람이 본다)
    assert "다음  고르신 안의 일만 만듭니다: (가) 원인 분석 — 열이 안 나옴 / (나) 요구사항 개요 — 결제 수단 열" in out, out


def test_other_parents_may_still_have_several_children(run_dir):
    run_dir.task("T001", "기획", kind="brief", block="기획", status="완료", approved="2026-12-14 10:00:00", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("상세 — a", "req-detail") + row("상세 — b", "req-detail"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0 and len(made(run_dir)) == 2, p.output


def test_question_documents_name_the_option_groups_the_script_takes():
    module = (ROOT / "references" / "kinds" / "question" / "branch.md").read_text(encoding="utf-8")
    assert "references/kinds/question/branch.md" in (ROOT / "references" / "kinds" / "question.md").read_text(encoding="utf-8")
    order = (ROOT / "references" / "kinds" / "question" / "main-order.md").read_text(encoding="utf-8")
    assert "근거(파일:줄)는 「본문」" in module   # 질문 글에 파일:줄을 쓰면 사람의 말 검사(plain_text)에 걸린다
    for key in ("`- option: 시작/가`", "`- option: 시작/나`", "`- option: 나눔/가`", "`- option: 나눔/나`", "`[백로그]`", "`[갈림길]`", "첫 줄"):
        assert key in module, key
    assert "나눔/뒤" not in module and "--backlog-option" not in order
    for call in ("--option 시작/나", "--option 시작/없음", "--option 나눔/가", "--option 나눔/나", "승인 원문"):
        assert call in order, call


def test_a_row_added_later_still_waits_for_the_code_row_before_it(run_dir):
    # 이어 만들 때도 같은 흐름의 앞 코드 행(이미 만든 것)에 자동으로 의존한다
    def impl(title):
        return row(title, "implementation", flow="dryrun").replace("#### 판정 기준", "#### 건드릴 파일\n- a.py\n\n#### 판정 기준")
    run_dir.task("T001", "설계", kind="design", block="설계", status="완료", approved="2026-12-14 10:00:00", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + impl("구현 — a") + impl("구현 — b"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    run_dir.result("T001", result() + "\n## 자식 목록\n" + impl("구현 — a") + impl("구현 — b") + impl("구현 — c"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0, p.output
    # 1.3.1 규칙: 「건드릴 파일」이 겹치는 앞 코드 행 모두(이미 만든 a, b)
    assert run_dir.tasks()["T004"]["depends_on"] == ["T002", "T003"], run_dir.tasks()["T004"]["depends_on"]


def test_delegation_never_closes_a_branch(run_dir):
    import test_delegation as td
    td.make(run_dir, tid="T001", kind="question", values="L1~L3",
            cells={"decide": "- [갈림길] 없던 동작이라 새 기능입니다. (가) 버그로 그대로 / (나) 새 기능으로. 추천: (나) [성질: 없음]"})
    g = td.gate(run_dir, "T001")
    assert g["closable"] is False and "사람이 고르는 질문" in g["why"], g


def test_a_branch_item_without_choice_letters_is_flagged(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result(decide="- [갈림길] 없던 동작이라 새 기능입니다\n  (가) 버그로 그대로 / (나) 새 기능으로") + "\n## 자식 목록\n" + row(*BUG) + row(*FEATURE))
    judged(run_dir)
    out = run_script("screen", run_dir.path, "T001").output
    assert "! 갈림길 질문의 첫 줄에 선택지" in out, out


def test_an_answer_given_before_the_task_was_asked_again_does_not_count(run_dir):
    import time
    question(run_dir, row(*BUG), row(*FEATURE), answer=None, decide=TYPE)
    run_dir.task("T001", "질문", kind="question", block="질문", status="승인대기", **V130)
    run_dir.result("T001", result(decide=TYPE) + "\n## 자식 목록\n" + row(*BUG) + row(*FEATURE))
    judged(run_dir)
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    assert run_script("task_set", run_dir.path, "T001", "--status", "진행", "--record", "승인|승인|1나, 진행").returncode == 0   # 답을 받고 다시 작업
    assert run_script("task_set", run_dir.path, "T001", "--status", "자체검증").returncode == 0
    judged(run_dir)
    time.sleep(1.1)
    assert run_script("task_set", run_dir.path, "T001", "--status", "승인대기").returncode == 0   # 다시 물음
    assert run_script("screen", run_dir.path, "T001", "--save").returncode == 0
    assert run_script("task_set", run_dir.path, "T001", "--status", "완료", "--record", "승인|승인|좋습니다").returncode == 0
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/나")
    assert p.returncode == 3 and "승인 원문" in p.output, p.output


def test_the_one_main_child_message_names_the_backlog_row_not_the_refused_option():
    import spawn_children
    assert "--backlog-option" not in spawn_children.ONE_MAIN_CHILD and "[백로그]" in spawn_children.ONE_MAIN_CHILD


# ---------------------------------------------------------------- 독립 검토에서 나온 우회

def test_rows_changed_after_the_person_answered_are_refused(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), answer="1가, 진행")
    swapped = row(BUG[0], BUG[1], "시작/나", BUG[3]) + row(FEATURE[0], FEATURE[1], "시작/가")   # 안의 표를 서로 바꿈
    run_dir.result("T001", result(decide=TYPE) + "\n## 자식 목록\n" + swapped)
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가")
    assert p.returncode == 3 and "물은 뒤" in p.output, p.output
    assert made(run_dir) == {}


def test_row_edits_that_do_not_touch_the_choice_are_still_taken(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), answer="1가, 진행")
    run_dir.result("T001", result(decide=TYPE) + "\n## 자식 목록\n" + row(*BUG).replace("요청 원문", "요청 원문(형식만 고침)") + row(*FEATURE))
    assert run_script("spawn_children", run_dir.path, "T001", "--option", "시작/가").returncode == 0


def test_a_branch_question_without_option_rows_is_stopped_before_asking(run_dir):
    # (나)의 행을 쓰지 않는 갈림길이어도 (가)의 행에는 안을 단다. 안이 없으면 답과 상관없이 그 행이 생긴다
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result(decide="- [갈림길] 고칠 코드가 없습니다. (가) 그대로 / (나) 배포만") + "\n## 자식 목록\n" + row("설계 — dev 배포", "design"))
    judged(run_dir)
    p = run_script("task_set", run_dir.path, "T001", "--status", "승인대기")
    assert p.returncode == 3 and "- option:" in p.output, p.output


def test_a_branch_item_written_after_the_check_still_makes_nothing(run_dir):
    # 넘길 때의 점검을 지난 뒤에 `[갈림길]` 질문만 더해도 자식 만들기가 같은 것을 다시 본다
    question(run_dir, row("설계 — dev 배포", "design"), answer="1나, 진행", decide="- [갈림길] 고칠 코드가 없습니다. (가) 그대로 / (나) 배포만")
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "- option:" in p.output and made(run_dir) == {}, p.output


def test_two_start_rows_are_stopped_before_the_task_is_closed(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="자체검증", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("요구사항 개요 — 열 추가", "req-overview") + row("원인 분석 — 날짜 밀림", "root-cause", flow="dryrun"))
    judged(run_dir)
    for args in (("--status", "승인대기"), ("--status", "완료", "--record", "알림|지나감|")):
        p = run_script("task_set", run_dir.path, "T001", *args)
        assert p.returncode == 3 and "본 task는 하나" in p.output, p.output


def test_old_style_alternative_titles_count_as_start_rows(run_dir):
    question(run_dir, row("[안 가] 요구사항 개요 — 열 추가", "req-overview"), row("[안 나] 원인 분석 — 날짜 밀림", "root-cause", flow="dryrun"))
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output
    assert made(run_dir) == {}


def test_a_question_started_before_this_rule_keeps_its_old_rule(run_dir):
    run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", **OLD)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("요구사항 개요 — 열 추가", "req-overview") + row("원인 분석 — 날짜 밀림", "root-cause", flow="dryrun"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0


def test_a_question_started_on_the_released_1_3_1_keeps_its_old_rule(run_dir):
    # 1.3.1은 이 규칙 없이 나간 판이다. 그 판으로 시작한 실행은 중간에 규칙이 바뀌지 않는다
    run_dir.task("T001", "질문", kind="question", block="질문", status="완료", approved="2026-12-14 10:00:00", started_version="1.3.1", rules="2")
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("요구사항 개요 — 열 추가", "req-overview") + row("원인 분석 — 날짜 밀림", "root-cause", flow="dryrun"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0


def test_the_parent_key_cannot_carry_a_second_start_task(run_dir, tmp_path):
    body = tmp_path / "body.md"
    body.write_text("## 범위\n요청 ②\n\n## 판정 기준\n1. 자체 검증\n", encoding="utf-8")
    question(run_dir, row("요구사항 개요 — 열 추가", "req-overview"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    p = run_script("task_set", run_dir.path, "new", "--kind", "root-cause", "--title", "원인 분석 — 날짜 밀림", "--flow", "dryrun",
                   "--body-from", str(body), "parent=T001")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output
    p = run_script("task_set", run_dir.path, "new", "--kind", "root-cause", "--title", "원인 분석 — 날짜 밀림", "--flow", "dryrun", "--body-from", str(body))
    assert p.returncode == 0, p.output
    p = run_script("task_set", run_dir.path, p.output.split()[-1], "parent=T001")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output


def test_a_held_start_task_cannot_come_back_beside_its_replacement(run_dir):
    question(run_dir, row("원인 분석 — 열이 안 나옴", "root-cause", flow="dryrun"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    assert run_script("task_set", run_dir.path, "T002", "--status", "보류", "--record", "보류|유형이 다름|새 기능이었다").returncode == 0
    run_dir.result("T001", result() + "\n## 자식 목록\n" + row("요구사항 개요 — 결제 수단 열", "req-overview"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    p = run_script("task_set", run_dir.path, "T002", "--status", "대기", "--record", "승인|다시|다시 버그로")
    assert p.returncode == 3 and "본 task는 하나" in p.output, p.output


def test_an_answer_written_on_two_lines_is_read(run_dir):
    question(run_dir, row(*BUG), row(*FEATURE), answer="1나\n진행")
    p = run_script("spawn_children", run_dir.path, "T001", "--option", "시작/나")
    assert p.returncode == 0, p.output


def test_titles_the_head_file_stores_differently_are_not_made_twice(run_dir):
    def impl(title):
        return row(title, "implementation", flow="dryrun").replace("#### 판정 기준", "#### 건드릴 파일\n- a.py\n\n#### 판정 기준")
    run_dir.task("T001", "설계", kind="design", block="설계", status="완료", approved="2026-12-14 10:00:00", **V130)
    run_dir.result("T001", result() + "\n## 자식 목록\n" + impl("[백로그] 구현 [V-03]") + impl("구현 # 주석"))
    assert run_script("spawn_children", run_dir.path, "T001").returncode == 0
    n = len(run_dir.tasks())
    p = run_script("spawn_children", run_dir.path, "T001")
    assert p.returncode == 0 and len(run_dir.tasks()) == n and p.output.count("이미 있음") == 2, p.output
