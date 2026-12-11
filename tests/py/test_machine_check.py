"""기계 대조 `machine_check.py`의 「건드릴 파일」 패턴 시험.

형식 `references/formats/task-file.md` 「건드릴 파일」: 한 줄에 `- 경로` 하나, `*`·`**` 가능, 설명은 괄호나 ` — ` 뒤에.
`allowed_patterns`는 줄마다 설명과 백틱을 떼고(라이브러리의 같은 떼기 `_touch_line`) 경로만 패턴으로 쓴다.
"""
import machine_check


def _task(touch):
    return {"_sections": {"건드릴 파일": touch}}


def test_description_after_dash_and_in_parens_is_dropped():
    pats = machine_check.allowed_patterns(_task("- scripts/kinds.py — brief children 한 값만\n- docs/a.md (설명)"))
    assert machine_check.matches("scripts/kinds.py", pats)
    assert machine_check.matches("docs/a.md", pats)
    assert pats == ["scripts/kinds.py", "docs/a.md"]


def test_backticks_are_dropped():
    pats = machine_check.allowed_patterns(_task("- `scripts/board.py` — 표시"))
    assert pats == ["scripts/board.py"]
    assert machine_check.matches("scripts/board.py", pats)


def test_glob_patterns_still_match_and_outside_file_does_not():
    pats = machine_check.allowed_patterns(_task("- tests/**/*.py (시험)\n- docs/* — 문서\n- scripts/\n본문 줄(목록 기호 없음) other.py"))
    assert pats == ["tests/**/*.py", "docs/*", "scripts/"]
    assert machine_check.matches("tests/py/test_x.py", pats)
    assert machine_check.matches("docs/b.md", pats)
    assert machine_check.matches("scripts/exec.py", pats)
    # 양성 대조는 위 세 줄. 목록 기호가 없는 줄의 토큰과 목록 밖 파일은 대상 밖
    assert not machine_check.matches("other.py", pats)
    assert not machine_check.matches("README.md", pats)


# ---------------------------------------------------------------- 시작 뒤 기록에 없는 커밋(작성자가 커밋한 변경)도 대조한다

import subprocess

import pytest

import devflow_lib as lib
from conftest import run_script, write

V131 = {"started_version": "1.3.1", "rules": "2"}


def git(cwd, *args):
    out = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t"] + list(args),
                         check=True, capture_output=True, encoding="utf-8")
    return out.stdout.strip()


@pytest.fixture
def code(tmp_path, run_dir):
    """흐름 a의 코드 폴더(커밋 하나)와 그 흐름에서 시작 전인 구현 task T001(건드릴 파일 src/a.ts)."""
    folder = tmp_path / "code"
    folder.mkdir()
    git(folder, "init", "-q")
    write(folder / "src" / "a.ts", "export const a = 1;\n")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "base")
    run_dir.flow("a", dir=str(folder), status="진행")
    run_dir.task("T001", "구현", {"건드릴 파일": "- src/a.ts"}, kind="implementation", block="구현", status="대기", flow="a", **V131)
    return folder


def start(run_dir):
    p = run_script("task_set", run_dir.path, "T001", "--status", "진행")
    assert p.returncode == 0, p.output
    return run_dir.tasks()["T001"]


def check(run_dir, folder):
    return run_script("machine_check", folder, run_dir.task_dir("T001") / "task.md")


def test_start_records_the_code_folder_head(run_dir, code):
    t = start(run_dir)
    assert str(t.get("start_commit", "")) == git(code, "rev-parse", "HEAD")


def test_writer_commit_does_not_hide_changes(run_dir, code):
    """결함: 작성자가 커밋하면 `git status`가 비어 대상 밖 파일·설정 변경이 `변경 파일 0개 … 걸린 것 없음`으로 지나갔다."""
    start(run_dir)
    write(code / "src" / "a.ts", "export const a = 2;\n")
    write(code / "infra" / "deploy.yml", "replicas: 9\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "작성자가 한 커밋")
    sha = git(code, "rev-parse", "HEAD")
    p = check(run_dir, code)
    assert p.returncode == 3, p.output
    assert "변경 파일 2개" in p.stdout and "대상 밖 파일 1개: infra/deploy.yml" in p.stdout
    assert "시작 뒤 기록에 없는 커밋 1개({})".format(sha[:7]) in p.stdout


def test_in_scope_writer_commit_is_still_flagged(run_dir, code):
    start(run_dir)
    write(code / "src" / "a.ts", "export const a = 2;\n")
    git(code, "commit", "-qam", "작성자가 한 커밋")
    p = check(run_dir, code)
    assert p.returncode == 3 and "시작 뒤 기록에 없는 커밋 1개" in p.stdout and "대상 밖 파일" not in p.stdout, p.output


def test_recorded_commits_and_merges_are_not_counted(run_dir, code):
    """대조: 다른 task의 기록된 커밋과 받아온 병합은 이 task의 변경이 아니다."""
    start(run_dir)
    write(code / "docs" / "other.md", "다른 task\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "다른 task의 커밋")
    run_dir.task("T002", "다른 구현", {"건드릴 파일": "- docs/other.md"}, kind="implementation", block="구현", status="완료", flow="a",
                 commit=git(code, "rev-parse", "--short", "HEAD"), **V131)
    main = git(code, "rev-parse", "--abbrev-ref", "HEAD")
    git(code, "checkout", "-qb", "side", "HEAD~1")
    write(code / "lib" / "pulled.ts", "export {};\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "받아올 변경")
    git(code, "checkout", "-q", main)
    run_dir.flow("a", dir=str(code), status="진행", sync_pending="[side]")   # 받아올 것으로 적힌 가지
    git(code, "merge", "-q", "--no-ff", "-m", "받아오기", "side")
    p = check(run_dir, code)
    assert p.returncode == 0 and "변경 파일 0개" in p.stdout and "기록에 없는 커밋" not in p.stdout, p.output


def test_commits_pulled_by_fast_forward_from_a_source_are_not_counted(run_dir, code):
    """대조: 개발 기준 브랜치에 사람이 올린 커밋을 앞감기로 받아도 이 task의 커밋이 아니다."""
    main = git(code, "rev-parse", "--abbrev-ref", "HEAD")
    git(code, "checkout", "-qb", "flow-a")
    text = (run_dir.path / "run.md").read_text(encoding="utf-8").replace("status: 진행", "status: 진행\nbase_branch: " + main, 1)
    write(run_dir.path / "run.md", text)
    assert lib.run_meta(str(run_dir.path)).get("base_branch") == main
    start(run_dir)
    git(code, "checkout", "-q", main)
    write(code / "README.md", "사람이 올림\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "사람의 커밋")
    git(code, "checkout", "-q", "flow-a")
    git(code, "merge", "-q", "--ff-only", main)
    p = check(run_dir, code)
    assert p.returncode == 0 and "기록에 없는 커밋" not in p.stdout, p.output


def test_task_without_start_commit_is_checked_as_before(run_dir, code):
    """대조: 이 고침 앞에 시작한 task(start_commit 없음)는 작업 트리만 본다."""
    run_dir.task("T001", "구현", {"건드릴 파일": "- src/a.ts"}, kind="implementation", block="구현", status="진행", flow="a", **V131)
    write(code / "infra" / "deploy.yml", "replicas: 9\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "커밋")
    p = check(run_dir, code)
    assert p.returncode == 0 and "변경 파일 0개" in p.stdout, p.output


def test_writer_commit_keeps_test_changes_and_security_signals(run_dir, code):
    write(code / "src" / "a.test.ts", 'it("x", () => {\n  expect(a).toBe(1);\n});\n')
    git(code, "add", "-A")
    git(code, "commit", "-qm", "시험")
    run_dir.task("T001", "구현", {"건드릴 파일": "- src/a.ts\n- src/a.test.ts"}, kind="implementation", block="구현", status="대기", flow="a", **V131)
    start(run_dir)
    write(code / "src" / "a.test.ts", 'it.skip("x", () => {\n  expect(a).toBe(1);\n});\n')
    write(code / "src" / "a.ts", "export const a = 1;\nexport const jwt = verifyToken(x);\n")
    git(code, "commit", "-qam", "작성자가 한 커밋")
    p = check(run_dir, code)
    assert p.returncode == 3, p.output
    assert "시험 끄기·삭제 1줄" in p.stdout and "보안 신호: " in p.stdout, p.output


# ---------------------------------------------------------------- 독립 검토가 찾은 것: 커밋 대조를 피하는 길과 잘못 걸리는 길

def stray(code, name="infra/deploy.yml"):
    write(code / name, "replicas: 9\n")
    git(code, "add", "-A")


def test_amending_the_start_commit_is_flagged(run_dir, code):
    """결함: 작성자가 시작 커밋을 고쳐 쓰면(amend·rebase·reset) 시작 커밋이 이력에서 빠져 대조를 조용히 건너뛰었다."""
    start(run_dir)
    stray(code)
    git(code, "commit", "-q", "--amend", "-m", "고쳐 쓴 커밋")
    p = check(run_dir, code)
    assert p.returncode == 3, p.output
    assert "시작 커밋" in p.stdout and "이력에 없음" in p.stdout and "대상 밖 파일 1개: infra/deploy.yml" in p.stdout, p.output


def test_merge_of_a_side_branch_that_is_not_a_source_is_flagged(run_dir, code):
    """결함: 작성자가 옆 가지에 커밋하고 병합하면 병합도 그 안의 변경도 세지 않았다. 받아오기 출처에서 닿지 않는 병합은 이 task의 변경이다."""
    start(run_dir)
    main = git(code, "rev-parse", "--abbrev-ref", "HEAD")
    git(code, "checkout", "-qb", "writer-side")
    stray(code)
    git(code, "commit", "-qm", "옆 가지 커밋")
    git(code, "checkout", "-q", main)
    git(code, "merge", "-q", "--no-ff", "-m", "작성자의 병합", "writer-side")
    p = check(run_dir, code)
    assert p.returncode == 3 and "기록에 없는 커밋 1개" in p.stdout and "대상 밖 파일 1개: infra/deploy.yml" in p.stdout, p.output


def test_merge_from_a_source_is_still_not_counted(run_dir, code):
    """대조: 받아오기 출처(flow.md `sync_pending`)에서 닿는 병합은 받아온 것이다."""
    start(run_dir)
    main = git(code, "rev-parse", "--abbrev-ref", "HEAD")
    git(code, "checkout", "-qb", "harness/other")
    stray(code, "lib/pulled.ts")
    git(code, "commit", "-qm", "다른 흐름의 변경")
    git(code, "checkout", "-q", main)
    run_dir.flow("a", dir=str(code), status="진행", sync_pending="[harness/other]")
    git(code, "merge", "-q", "--no-ff", "-m", "받아오기", "harness/other")
    p = check(run_dir, code)
    assert p.returncode == 0 and "기록에 없는 커밋" not in p.stdout, p.output


def test_cherry_picked_copy_of_a_recorded_commit_is_known(run_dir, code, tmp_path):
    """결함: 칸에서 한 커밋을 흐름 브랜치에 cherry-pick으로 넣으면 기록에는 넣은 쪽 해시만 남아, 칸에 남은 원래 커밋이 작성자 커밋으로 걸렸다."""
    start(run_dir)
    base = git(code, "rev-parse", "HEAD")
    main = git(code, "rev-parse", "--abbrev-ref", "HEAD")
    slot = tmp_path / "slot"
    git(code, "worktree", "add", "-q", "--detach", str(slot), base)
    write(slot / "src" / "a.ts", "export const a = 2;\n")
    git(slot, "commit", "-qam", "칸에서 메인이 한 커밋")
    write(code / "docs" / "other.md", "먼저 들어간 다른 task\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "다른 task")
    other = git(code, "rev-parse", "HEAD")
    git(code, "cherry-pick", git(slot, "rev-parse", "HEAD"))
    picked = git(code, "rev-parse", "HEAD")
    run_dir.task("T002", "다른 구현", {"건드릴 파일": "- docs/other.md"}, kind="implementation", block="구현", status="완료", flow="a", commit=other, **V131)
    run_dir.task("T001", "구현", {"건드릴 파일": "- src/a.ts"}, kind="implementation", block="구현", status="진행", flow="a",
                 start_commit=base, commit=picked, **V131)
    p = check(run_dir, slot)   # 칸의 끝은 넣기 전의 원래 커밋이다
    assert p.returncode == 0 and "기록에 없는 커밋" not in p.stdout, p.output


def test_other_tasks_recorded_changes_are_not_attributed(run_dir, code):
    """결함: 기록에 없는 커밋이 하나 있으면 시작 커밋부터의 차이 전체를 써서, 다른 task의 기록된 변경이 이 task의 보안 신호·시험 변화로 나왔다."""
    write(code / "src" / "b.test.ts", 'it("b", () => {\n  expect(1).toBe(1);\n});\n')
    git(code, "add", "-A")
    git(code, "commit", "-qm", "시험")
    run_dir.task("T001", "구현", {"건드릴 파일": "- src/a.ts"}, kind="implementation", block="구현", status="대기", flow="a", **V131)
    start(run_dir)
    (code / "src" / "b.test.ts").unlink()
    write(code / "src" / "auth.ts", "export const ok = verifyToken(x);\n")
    git(code, "add", "-A")
    git(code, "commit", "-qm", "다른 task의 기록된 커밋")
    run_dir.task("T002", "다른 구현", {"건드릴 파일": "- src/auth.ts"}, kind="implementation", block="구현", status="완료", flow="a",
                 commit=git(code, "rev-parse", "HEAD"), **V131)
    write(code / "src" / "a.ts", "export const a = 2;\n")
    git(code, "commit", "-qam", "작성자가 한 커밋")
    p = check(run_dir, code)
    assert p.returncode == 3 and "기록에 없는 커밋 1개" in p.stdout, p.output
    assert "보안 신호" not in p.stdout and "시험 끄기·삭제" not in p.stdout, p.output


def test_start_commit_is_filled_later_when_the_folder_did_not_exist_at_start(run_dir, code):
    """결함: 코드 폴더가 아직 없을 때 시작한 task(새 흐름의 첫 코드 task)는 시작 커밋이 끝내 적히지 않았다."""
    run_dir.flow("a", dir="", status="폴더 없음")
    assert "start_commit" not in start(run_dir) or not start_value(run_dir)
    run_dir.flow("a", dir=str(code), status="진행")
    p = run_script("task_set", run_dir.path, "T001", "running_agent=writer-1")
    assert p.returncode == 0, p.output
    assert start_value(run_dir) == git(code, "rev-parse", "HEAD")


def start_value(run_dir):
    return str(run_dir.tasks()["T001"].get("start_commit", "") or "").strip()
