"""검토용 파일만 구글 드라이브 동기화 폴더로 복사한다 — 김이사가 드라이브에서 읽어 자동 검토하기 위함.
  설정: setup_drive.bat (구글 드라이브 데스크톱의 '내 드라이브' 폴더를 찾아 data/drive.json 에 저장)
  실행: python export_drive.py   (daily_run.bat / weekly_run.bat 끝에 자동)
  복사 대상: live_vod/*.json(방송 자막), live_calls.json, ledger.csv, results.json, summary.txt, report.md,
            pending_review.txt, *.log 요약. 토큰·세션·키 파일(tg_bot.json, tg_session, site.json, anthropic.json)은 복사하지 않는다.
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
CFG = DATA / "drive.json"
FILES = ["live_calls.json", "ledger.csv", "results.json", "summary.txt", "report.md", "report.html", "pending_review.txt", "vod_review.txt", "health.txt", "update.log", "auto_update.log",
         "daily.log", "weekly.log", "live.log", "vod.log", "yt_live_run.log", "extract_run.log", "drive_upload_run.log",
         "yt_live_state.json", "extract_state.json",
         # 관심종목 장부·알림 기록·이름 미확인 강조(대표 결정 2026-11-20) — 김이사가 후보·알림이 맞는지 대조
         "watchlist.json", "watch.log", "tg_fast.log", "watch_last.log", "watch_review.txt", "forecasts.json", "inbox_done.json",
         # 게시판·텔레그램 원본(대표 결정 2026-11-12) — 새 글이 콜인지 매일 대조하기 위해. 드라이브(비공개)에만, 레포에는 올리지 않는다.
         "yt_result.json", "result.json"]


def find_drive_root():
    home = Path.home()
    cands = [home / "내 드라이브", home / "My Drive", home / "Google Drive" / "내 드라이브", home / "Google Drive" / "My Drive"]
    for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
        cands += [Path(f"{letter}:/내 드라이브"), Path(f"{letter}:/My Drive")]
    for c in cands:
        if c.is_dir():
            return c
    return None


def target_dir():
    cfg = json.loads(CFG.read_text("utf-8")) if CFG.exists() else {}
    if cfg.get("dir"):
        return Path(cfg["dir"])
    root = find_drive_root()
    return root / "call-verify-sync" if root else None


PHOTO_SKIP = ("사생팬",)  # 대표 지시(12/2): 사생팬알림방은 제외


def recent_photos(since_ts, limit=40):
    """알림방 사진(data/tg_media) 중 since_ts 이후 저장된 것 — 김이사가 차트 이미지를 직접 읽어 콜을 확인(대표 승인 12/2 ①안).
    사진마다 채널·시각·글을 함께 적은 목록(photos_index.txt)을 만든다. 돌려주는 값: [사진 경로...], 목록 문자열"""
    media = DATA / "tg_media"
    if not media.is_dir():
        return [], ""
    try:
        msgs = json.loads((DATA / "result.json").read_text("utf-8")).get("messages", [])
    except Exception:
        msgs = []
    by_media = {m.get("media"): m for m in msgs if m.get("media")}
    out, lines = [], []
    for f in sorted(media.glob("*"), key=lambda p: p.stat().st_mtime):
        if f.stat().st_mtime <= since_ts or f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        m = by_media.get(f.name, {})
        ch = m.get("channel", "")
        if any(k in ch for k in PHOTO_SKIP):
            continue
        out.append(f)
        when = datetime.fromtimestamp(m["date_unixtime"]).strftime("%m-%d %H:%M") if m.get("date_unixtime") else "?"
        lines.append(f"{f.name} | {ch or '?'} | {when} | {(m.get('text') or '').replace(chr(10), ' / ')[:300]}")
    out, lines = out[-limit:], lines[-limit:]
    return out, "\n".join(lines)


def collect():
    """복사 대상 파일 목록 (data/ 안의 검토용 파일만)."""
    out = [DATA / n for n in FILES if (DATA / n).exists()]
    vod = DATA / "live_vod"
    if vod.is_dir():
        out += sorted(vod.glob("*.json"))
    diag = DATA / "diag"
    if diag.is_dir():  # 자막 수집 실패 시 화면 진단(HTML·캡처·후보 목록) — 김이사가 정확히 고치기 위한 자료
        out += sorted(diag.glob("*"))[-6:]
    return out


def main():
    dst = target_dir()
    if not dst:
        # 드라이브 데스크톱 폴더가 없으면 브라우저(유튜브 로그인 프로필)로 드라이브 웹에 직접 올린다
        import subprocess
        print("구글 드라이브 데스크톱 폴더가 없어 브라우저 업로드로 대신합니다.")
        sys.exit(subprocess.run([sys.executable, str(HERE / "drive_upload.py")]).returncode)
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "live_vod").mkdir(exist_ok=True)
    n = 0
    for name in FILES:
        src = DATA / name
        if src.exists():
            shutil.copy2(src, dst / name)
            n += 1
    vod = DATA / "live_vod"
    if vod.is_dir():
        for f in vod.glob("*.json"):
            shutil.copy2(f, dst / "live_vod" / f.name)
            n += 1
    (dst / "_last_sync.txt").write_text(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "utf-8")
    print(f"드라이브 동기화 폴더로 {n}개 복사 → {dst}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"✖ 복사 실패: {type(exc).__name__}: {exc}")
        sys.exit(1)
