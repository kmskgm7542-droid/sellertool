"""
텔레그램 콜 수시 반영(대표 요청 2026-12-01 "시간 관계없이 확인하고 적용") — 관심종목 확인(watch_run.bat, 10분마다) 앞에서 돈다.
  1) 텔레그램 채널 새 글 받기(tg_collect.py --auto, 20분 간격) · 장중(평일 09:00~15:40)에는 1시간마다 알림방 새 사진을 드라이브에(drive_upload.py --photos)
  2) '정보 알림 채널'에 새 알림이 왔으면 유튜브 게시판도 받기(yt_posts.py, 창 없이)
  3) 새 글이 있으면 장부 갱신(run.mjs parse … --tg / parse yt_result.json → merge)
  → 이어서 watch.mjs 가 새 콜을 '콜' 항목으로 올리고(📌 추적 시작) 매수·손절·목표 도달을 알린다.
  다른 예약 실행과 겹치는 시간(18:05~18:50 업데이트·방송 자막, 21:20~22:50 일일·주간)은 건너뛴다.
  방송 대기(평일 14:35~17:00)에는 텔레그램 글·장부는 계속 받고 브라우저를 쓰는 일(사진 업로드·유튜브 게시판)만 대기 뒤로 미룬다.
  data/ 는 PC 에만 있다(콜 원문 레포에 안 올림).
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
STATE = DATA / "tg_fast_state.json"
LOCK = DATA / "tg_fast.lock"
LOG = DATA / "tg_fast.log"
EVERY_MIN = 20
KST = timezone(timedelta(hours=9))


def busy(now):
    hm = now.hour * 60 + now.minute
    wd = now.weekday() < 5
    if 18 * 60 + 5 <= hm <= 18 * 60 + 50:  # 18:10 자동 업데이트(코드 교체)·18:30 방송 자막
        return True
    if 21 * 60 + 20 <= hm <= 22 * 60 + 50:  # 21:30 일일·일요일 22:00 주간
        return True
    return False


def browser_busy(now):
    """방송 대기(평일 14:35~17:00, live_run 이 봇·브라우저를 씀) — 이때는 브라우저를 쓰는 일(사진 업로드·유튜브 게시판)만 미룬다.
    텔레그램 글 받기와 장부 반영은 계속한다(12/28 16:16 글이 17:10 에야 잡힌 지연 — 대표 승인 12/29)."""
    hm = now.hour * 60 + now.minute
    return now.weekday() < 5 and 14 * 60 + 35 <= hm <= 17 * 60


def log(s):
    line = f"[{datetime.now(KST):%m-%d %H:%M}] {s}"
    print(line)
    try:
        old = LOG.read_text("utf-8").splitlines()[-300:] if LOG.exists() else []
        LOG.write_text("\n".join(old + [line]) + "\n", "utf-8")
    except Exception:
        pass


def counts():
    """result.json 의 채널별 글 수"""
    try:
        msgs = json.loads((DATA / "result.json").read_text("utf-8")).get("messages", [])
    except Exception:
        return {}
    out = {}
    for m in msgs:
        out[m.get("channel", "")] = out.get(m.get("channel", ""), 0) + 1
    return out


def node():
    for c in (shutil.which("node"), os.path.expandvars(r"%ProgramFiles%\nodejs\node.exe"), os.path.expandvars(r"%LocalAppData%\Programs\nodejs\node.exe")):
        if c and Path(c).exists():
            return c
    return None


def run(args, timeout, env=None):
    try:
        r = subprocess.run(args, cwd=HERE, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        return r.returncode, " / ".join(t.strip() for t in tail)[:200]
    except subprocess.TimeoutExpired:
        return -1, f"시간 초과({timeout}초)"


def photos_hourly(st, now):
    """장중(평일 09:00~15:40) 1시간마다 알림방 새 사진을 드라이브에 올린다 → 김이사가 정각 20분쯤 차트를 읽고 콜을 확인(대표 승인 12/2)."""
    hm = now.hour * 60 + now.minute
    if now.weekday() >= 5 or not (9 * 60 <= hm <= 15 * 60 + 40) or time.time() - st.get("photo_last", 0) < 55 * 60:
        return
    media = DATA / "tg_media"
    ps = DATA / "photo_upload.json"
    last = json.loads(ps.read_text("utf-8")).get("last", 0) if ps.exists() else time.time() - 3 * 3600
    if not ps.exists():  # 처음: 최근 3시간 것부터
        ps.write_text(json.dumps({"last": last}), "utf-8")
    if not media.is_dir() or not any(p.stat().st_mtime > last for p in media.iterdir()):
        return
    st["photo_last"] = time.time()
    STATE.write_text(json.dumps(st), "utf-8")
    rc, msg = run([sys.executable, "-u", "drive_upload.py", "--photos"], 600, dict(os.environ, CV_HEADLESS="1"))
    log(f"알림방 사진 드라이브 업로드: {msg}" if rc == 0 else f"알림방 사진 업로드 실패(18:30·21:30 업로드에 포함): {msg}")


def main():
    DATA.mkdir(exist_ok=True)
    now = datetime.now(KST)
    if busy(now) or "--force" not in sys.argv and not (DATA / "tg_config.json").exists():
        return
    st = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {}
    if "--force" not in sys.argv and time.time() - st.get("last", 0) < EVERY_MIN * 60 - 30:
        return
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 30 * 60:  # 앞 실행이 아직 도는 중
        return
    LOCK.write_text(str(os.getpid()))
    try:
        st["last"] = time.time()
        STATE.write_text(json.dumps(st), "utf-8")
        before = counts()
        rc, msg = run([sys.executable, "-u", "tg_collect.py", "--auto"], 300)
        after = counts()
        new = {ch: n - before.get(ch, 0) for ch, n in after.items() if n > before.get(ch, 0)}
        if rc != 0:
            log(f"텔레그램 수집 실패: {msg}")
        hold = browser_busy(now)
        if not hold:
            photos_hourly(st, now)
        # 방송 대기 중에 온 '정보 알림'(유튜브 게시판 새 글)은 표시해 두었다가 대기가 끝난 첫 실행에서 받는다
        yt_due = any("정보" in ch for ch in new) or bool(st.get("yt_pending"))
        if yt_due and hold and not st.get("yt_pending"):
            st["yt_pending"] = True
            STATE.write_text(json.dumps(st), "utf-8")
        if not new and not (yt_due and not hold):
            return
        if new:
            log("텔레그램 새 글: " + ", ".join(f"{ch} {n}건" for ch, n in new.items()))
        nd = node()
        if not nd:
            log("Node.js 없음 — 장부 갱신은 21:30 일일 실행에서")
            return
        steps = []
        if any(ch and "사생팬" not in ch and "정보" not in ch for ch in new):
            steps.append([nd, "run.mjs", "parse", "data/result.json", "--tg"])
        if yt_due and not hold:  # 유튜브 게시판 새 글 알림 → 게시판 받기(창 없이)
            st["yt_pending"] = False
            STATE.write_text(json.dumps(st), "utf-8")
            env = dict(os.environ, CV_HEADLESS="1")
            rc, msg = run([sys.executable, "-u", "yt_posts.py"], 600, env)
            log(f"유튜브 게시판: {msg}" if rc == 0 else f"유튜브 게시판 실패(21:30 일일 실행에서 다시): {msg}")
            if rc == 0:
                steps.append([nd, "run.mjs", "parse", "data/yt_result.json"])
        for s in steps:
            rc, msg = run(s, 120)
            if rc != 0:
                log(f"장부 해석 실패: {msg}")
                continue
            rc, msg = run([nd, "run.mjs", "merge"], 120)
            log(f"장부: {msg}")
    finally:
        try:
            LOCK.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # 수시 반영이 실패해도 가격 확인은 계속
        log(f"✖ {type(exc).__name__}: {exc}")
