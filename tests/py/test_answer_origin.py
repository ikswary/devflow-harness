"""승인 원문의 출처 대조(기록 점검 R6).

결함: `--record "지점|결정|원문"`의 원문은 메인이 적는 글자일 뿐이라, 사람이 하지 않은 말을 적어도 승인이 그대로 닫혔다.
`task_set.py`가 적는 때에 이 세션 기록(`~/.claude/projects/*/{세션 ID}.jsonl`)에서 사람이 한 말(친 메시지, AskUserQuestion의 답)을
찾아 task 폴더 `answer-origin.md`에 남기고, 못 찾은 줄은 기록 점검 R6으로 드러난다. 관문이 아니다(전이는 그대로 받는다).
세션 기록은 임시 홈 폴더 아래에 두고 `HOME`·`USERPROFILE`·`CLAUDE_CODE_SESSION_ID`를 바꿔 찾게 한다.
"""
import json
import time
from datetime import datetime, timezone

import pytest

import devflow_lib as lib
from conftest import run_script, write
from test_boundary_report import V130, judged, result

SID = "a6a6a6a6-0000-4000-8000-000000000000"
NOW = time.time()
ASKED = NOW - 600   # 물은 때(approval_requested)


def iso(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + "000Z"


def local(epoch):
    return datetime.fromtimestamp(epoch).strftime("%Y-%m-%d %H:%M:%S")


def typed(text, when=NOW - 60, **more):
    return dict({"type": "user", "timestamp": iso(when), "isSidechain": False, "message": {"role": "user", "content": text}}, **more)


def asked_tool(tool_id, name="AskUserQuestion"):
    return {"type": "assistant", "timestamp": iso(NOW - 120),
            "message": {"role": "assistant", "content": [{"type": "tool_use", "id": tool_id, "name": name, "input": {}}]}}


def tool_answer(tool_id, text, when=NOW - 60):
    return {"type": "user", "timestamp": iso(when),
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tool_id, "content": text}]}}


@pytest.fixture
def session(monkeypatch, tmp_path):
    def make(*entries, fresh=True):
        home = tmp_path / "home"
        if fresh:   # 적는 턴의 기록은 방금 것이다(메인이 스크립트를 부른 줄)
            entries += ({"type": "assistant", "timestamp": iso(time.time()), "message": {"role": "assistant", "content": []}},)
        write(home / ".claude" / "projects" / "D--sample" / (SID + ".jsonl"), "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries))
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.setenv("USERPROFILE", str(home))
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SID)
    return make


@pytest.fixture
def waiting(run_dir):
    """답을 기다리는 설계 task T001(물은 때 ASKED)."""
    run_dir.task("T001", "사진 저장 설계", kind="design", block="설계", status="승인대기", approval_requested=local(ASKED), **V130)
    run_dir.result("T001", result())
    judged(run_dir)
    return run_dir


def approve(run_dir, text="네 그대로 진행해 주세요", point="승인", decision="진행", status="완료"):
    args = ["--status", status] if status else []
    return run_script("task_set", run_dir.path, "T001", *args, "--record", "{}|{}|{}".format(point, decision, text))


def r6(run_dir):
    out = run_script("task_set", run_dir.path, "--check").stdout
    return [l for l in out.splitlines() if " R6: " in l]


def origin(run_dir):
    p = run_dir.task_dir("T001") / lib.ORIGIN_FILE
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def test_typed_answer_after_the_ask_is_found(waiting, session):
    session(typed("이전 말", when=ASKED - 900), typed("음.. 네  그대로 진행해 주세요\n고마워요"))
    p = approve(waiting)
    assert p.returncode == 0 and waiting.tasks()["T001"]["status"] == "완료", p.output
    assert "원문 대조" not in p.stdout and r6(waiting) == []
    assert "| 승인 | 있음 |" in origin(waiting)


def test_answer_that_nobody_typed_is_recorded_and_flagged(waiting, session):
    session(typed("설계 보여줘", when=ASKED - 900), typed("다른 이야기"))
    p = approve(waiting)
    assert p.returncode == 0 and waiting.tasks()["T001"]["status"] == "완료", "관문이 아니다: " + p.output
    assert any(l.startswith("! 원문 대조: ") for l in p.stdout.splitlines()), p.output
    found = r6(waiting)
    assert len(found) == 1 and "T001 R6: " in found[0] and "사용자 메시지에 없음" in found[0], found
    board = run_script("board", waiting.path, "--ready").stdout
    assert "! 기록 점검: T001 R6: " in board
    ack = run_script("task_set", waiting.path, "T001", "--record", "점검 확인|R6|내가 한 말 맞아")
    assert ack.returncode == 0 and r6(waiting) == [], ack.output


def test_answer_typed_only_before_the_ask_is_flagged_as_such(waiting, session):
    session(typed("네 그대로 진행해 주세요", when=ASKED - 900), typed("다른 이야기"))
    approve(waiting)
    found = r6(waiting)
    assert len(found) == 1 and "물은 때({}) 앞의 사용자 메시지에만 있음".format(local(ASKED)) in found[0], found


def test_only_a_persons_words_count(waiting, session):
    """사람이 한 말이 아닌 것: 훅·시스템이 넣은 줄(isMeta), 하위 에이전트 줄, 요약, 어시스턴트의 글, 다른 도구의 결과."""
    text = "네 그대로 진행해 주세요"
    session(typed(text, isMeta=True), typed(text, isSidechain=True), typed(text, isCompactSummary=True),
            typed("<task-notification>\n" + text + "\n</task-notification>"),
            {"type": "assistant", "timestamp": iso(NOW - 50), "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}},
            asked_tool("toolu_bash", name="Bash"), tool_answer("toolu_bash", text), typed("다른 이야기"))
    approve(waiting)
    assert len(r6(waiting)) == 1


def test_ask_tool_answer_counts(waiting, session):
    session(typed("설계 보여줘", when=ASKED - 900), asked_tool("toolu_ask"),
            tool_answer("toolu_ask", 'User has answered your questions: "승인할까요?"="승인". You can now continue.'))
    approve(waiting, text="승인", decision="승인")
    assert r6(waiting) == [] and "| 승인 | 있음 |" in origin(waiting)


def test_quotes_and_spaces_are_compared_loosely(waiting, session):
    session(typed('"사진"은   그대로\n진행'))
    approve(waiting, text='"사진"은 그대로 진행')
    assert r6(waiting) == []


def test_unreadable_session_is_not_a_finding(waiting, monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    p = approve(waiting)
    assert p.returncode == 0 and r6(waiting) == [] and "원문 대조" not in p.stdout
    assert "| 승인 | 못 봄(" in origin(waiting)


def test_session_without_any_typed_message_is_unreadable(waiting, session):
    """세션 기록의 꼴이 달라 사람의 말을 하나도 못 읽으면 없음이 아니라 못 봄이다."""
    session({"type": "assistant", "timestamp": iso(NOW - 50), "message": {"role": "assistant", "content": [{"type": "text", "text": "x"}]}})
    approve(waiting)
    assert r6(waiting) == [] and "| 승인 | 못 봄(" in origin(waiting)


def test_notice_delegated_and_check_lines_are_not_compared(waiting, session):
    session(typed("다른 이야기"))
    p = run_script("task_set", waiting.path, "T001", "--record", "점검 확인|R1|본 적 없는 말")
    assert p.returncode == 0 and origin(waiting) == "" and r6(waiting) == [], p.output
    assert lib.origin_checked("- 2026-12-11 10:00:00 | 승인 | 진행 | 원문: \"네\"") is True
    assert lib.origin_checked("- 2026-12-11 10:00:00 | 알림 | 물을 것 없음 | 원문: (알림, 답 없음)") is False
    assert lib.origin_checked("- 2026-12-11 10:00:00 | 승인 | 위임 2 전부 | 원문: \"알아서 해\"") is False
    assert lib.origin_checked("- 2026-12-11 10:00:00 | 점검 확인 | R6 | 원문: \"맞아\"") is False


def backdate(path, epoch):
    """파일 안의 오늘 시각(`YYYY-MM-DD HH:MM:SS`)을 모두 그때로 바꾼다(기다리지 않고 앞선 기록을 만든다)."""
    import re
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(local(NOW)[:10] + r" \d\d:\d\d:\d\d", local(epoch), text), encoding="utf-8", newline="\n")


def test_later_unfound_answer_is_flagged_again_after_an_ack(waiting, session):
    session(typed("다른 이야기"))
    approve(waiting, point="전제", decision="전1 됨", text="키 받았어요", status=None)
    assert len(r6(waiting)) == 1
    run_script("task_set", waiting.path, "T001", "--record", "점검 확인|R6|맞아")
    assert r6(waiting) == []
    for name in ("task.md", lib.ORIGIN_FILE):   # 그 답과 확인은 한 시간 전의 일이다
        backdate(waiting.task_dir("T001") / name, NOW - 3600)
    assert r6(waiting) == []
    approve(waiting)
    found = r6(waiting)
    assert len(found) == 1 and "`승인` 줄" in found[0], found


# ---------------------------------------------------------------- 일하는 도중에 친 말(대기열로 들어온 메시지)

def queued(text, when=NOW - 60, mode="prompt"):
    """메인이 일하는 도중에 들어온 메시지: `type: user` 줄이 아니라 `queued_command` 붙임으로 남는다."""
    return {"type": "attachment", "timestamp": iso(when),
            "attachment": {"type": "queued_command", "prompt": text, "commandMode": mode, "timestamp": iso(when)}}


def enqueued(text, when=NOW - 60):
    return {"type": "queue-operation", "operation": "enqueue", "timestamp": iso(when), "content": text}


def test_message_typed_while_the_main_was_working_counts(waiting, session):
    """결함: 일하는 도중에 친 답은 `type: user` 줄로 남지 않아, 사람이 한 말인데도 R6이 `없음`으로 걸렸다."""
    session(typed("설계 보여줘", when=ASKED - 900), queued("네 그대로 진행해 주세요"))
    approve(waiting)
    assert r6(waiting) == [] and "| 승인 | 있음 |" in origin(waiting)


def test_enqueued_message_counts(waiting, session):
    session(typed("설계 보여줘", when=ASKED - 900), enqueued("네 그대로 진행해 주세요\n"))
    approve(waiting)
    assert r6(waiting) == []


def test_queued_notifications_are_not_a_persons_words(waiting, session):
    text = "네 그대로 진행해 주세요"
    session(typed("다른 이야기"), queued("<task-notification>\n" + text, mode="task-notification"),
            enqueued("<task-notification>\n" + text), enqueued('<agent-message from="a1">\n' + text),
            {"type": "queue-operation", "operation": "dequeue", "timestamp": iso(NOW - 50)})
    approve(waiting)
    assert len(r6(waiting)) == 1


# ---------------------------------------------------------------- 독립 검토가 찾은 것

def test_question_text_of_the_ask_tool_is_not_the_persons_words(waiting, session):
    """결함: AskUserQuestion 결과를 통째로 사람의 말로 세어, 메인이 쓴 질문 글을 원문으로 적어도 `있음`이었다."""
    session(typed("설계 보여줘", when=ASKED - 900), asked_tool("toolu_ask"),
            tool_answer("toolu_ask", 'User has answered your questions: "이대로 운영에 배포해도 될까요?"="아니요, 다시 볼게요". You can now continue.'))
    approve(waiting, text="이대로 운영에 배포해도 될까요")
    assert len(r6(waiting)) == 1
    approve(waiting, text="아니요, 다시 볼게요", point="고침", decision="다시 봄", status=None)
    assert len(r6(waiting)) == 1, "답은 사람의 말이다"


def test_rows_marked_as_not_from_a_person_do_not_count(waiting, session):
    """세션 기록이 줄의 출처(origin.kind)를 적으면 사람(human)이 아닌 줄은 세지 않는다. 출처가 없는 줄은 전처럼 센다."""
    text = "네 그대로 진행해 주세요"
    session(typed("다른 이야기", origin={"kind": "human"}), typed(text, origin={"kind": "scheduled-task"}), typed(text, origin={"kind": "peer"}))
    approve(waiting)
    assert len(r6(waiting)) == 1


def test_words_typed_when_refusing_a_tool_count(waiting, session):
    said = "The user doesn't want to proceed with this tool use. The tool use was rejected. To tell you how to proceed, the user said:\n네 그대로 진행해 주세요"
    session(typed("설계 보여줘", when=ASKED - 900), asked_tool("toolu_bash", name="Bash"), tool_answer("toolu_bash", said))
    approve(waiting)
    assert r6(waiting) == []


def test_stale_session_log_is_unreadable_not_missing(waiting, session):
    """`/clear` 뒤 옛 세션 기록을 읽으면 지금 한 말이 거기 없다. 마지막 줄이 오래된 기록은 없음이 아니라 못 봄이다."""
    session(typed("설계 보여줘", when=NOW - 3 * 3600), typed("다른 이야기", when=NOW - 2 * 3600), fresh=False)
    approve(waiting)
    assert r6(waiting) == [] and "| 승인 | 못 봄(" in origin(waiting)


def test_unfound_answer_right_after_an_ack_is_still_flagged(waiting, session):
    """결함: 확인 뒤 60초 안에 적은 못 찾은 원문은 R6에 안 보였다(파일 시각의 허용 폭을 기록 시각에 썼음)."""
    session(typed("다른 이야기"))
    approve(waiting, point="전제", decision="전1 됨", text="키 받았어요", status=None)
    run_script("task_set", waiting.path, "T001", "--record", "점검 확인|R6|맞아")
    for name in ("task.md", lib.ORIGIN_FILE):   # 그 답과 확인은 5초 전의 일이다
        backdate(waiting.task_dir("T001") / name, time.time() - 5)
    assert r6(waiting) == []
    approve(waiting)
    assert len(r6(waiting)) == 1
