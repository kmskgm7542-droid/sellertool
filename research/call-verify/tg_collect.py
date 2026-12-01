"""
텔레그램 채널 수집기 — 대표 본인 계정으로 로그인해 구독 중인 알림 채널의 글을 내려받는다.

  실행: tg_collect.bat (또는 python tg_collect.py)
  1회 준비: https://my.telegram.org → API development tools → api_id / api_hash 발급
  첫 실행: 전화번호 + 텔레그램으로 오는 인증코드 입력 (한 번만, 이후 data/tg_session 재사용)
  결과: data/result.json — 텔레그램 데스크톱 내보내기와 같은 형식 (+ channel 필드)
        → run.mjs parse data/result.json 로 바로 이어진다

  data/ 폴더는 .gitignore 대상. 로그인 세션·콜 원문은 이 PC 밖으로 나가지 않는다.
  본인 검증용. 재배포·상품화 금지.
"""
import asyncio
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
sys.path.insert(0, str(HERE))
from runlog import start as _start_log  # noqa: E402

_start_log("tg", DATA)
try:
    from telethon import TelegramClient
except ImportError:
    print("telethon 이 없습니다. tg_collect.bat 으로 실행하거나: python -m pip install telethon")
    sys.exit(1)

CFG = DATA / "tg_config.json"
STATE = DATA / "tg_state.json"
OUT = DATA / "result.json"


def load(p, default):
    return json.loads(p.read_text("utf-8")) if p.exists() else default


def save(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), "utf-8")


# 예약 실행(daily_run·weekly_run)은 --auto 로 부른다 — 사람이 없으니 절대 입력을 기다리지 않는다.
# (11/27 '0902 사생팬알림방'이 '11/03 사생팬알림방'으로 이름이 바뀌자 번호 입력을 기다리며 이틀 넘게 멈췄던 일)
AUTO = "--auto" in sys.argv
PICK = "--pick" in sys.argv and not AUTO  # tg_pick.bat — 설정과 상관없이 목록을 보여주고 다시 고른다(채널 추가·변경)
MISSING = DATA / "tg_missing.json"  # 못 찾은 채널 — health.py 가 경보로 올린다


def ask(prompt):
    if AUTO:
        raise RuntimeError(f"예약 실행 중이라 입력을 받을 수 없습니다: {prompt.strip()} — tg_collect.bat 을 직접 실행하세요")
    return input(prompt).strip()


def base_name(s):
    """채널 이름 앞의 날짜·번호 표시를 뗀다: '0902 사생팬알림방'·'11/03 사생팬알림방' → '사생팬알림방'."""
    import re
    return re.sub(r"^[\s\d./\-_()\[\]]+", "", s or "").strip()


def match_channels(dialogs, wanted, ids):
    """wanted(이름 목록)를 dialogs 에서 찾는다. 1) 저장해 둔 채널 ID 2) 이름 포함 3) 앞 날짜를 뗀 이름이 같음.
    돌려주는 값: (찾은 [(원래 이름, dialog)], 못 찾은 이름 목록)"""
    found, missing = [], []
    for w in wanted:
        d = next((d for d in dialogs if ids.get(w) and d.id == ids[w]), None)
        d = d or next((d for d in dialogs if w in (d.name or "")), None)
        if not d and base_name(w):
            d = next((d for d in dialogs if base_name(d.name) == base_name(w)), None)
        if d:
            found.append((w, d))
        else:
            missing.append(w)
    return found, missing


async def pick_channels(client, cfg):
    """설정한 채널을 찾는다. 설정이 없거나(처음) 못 찾으면, 직접 실행일 때만 목록을 보여주고 번호로 고르게 한다."""
    # 이름순으로 정렬 — 텔레그램 기본 순서(최근 대화순)는 실행할 때마다 바뀌어 번호가 달라진다(12/1: 5번을 골랐는데 다른 방이 들어감)
    dialogs = sorted((d for d in await client.get_dialogs() if d.is_channel or d.is_group), key=lambda d: base_name(d.name) or (d.name or ""))
    wanted = cfg.get("channels") or []
    ids = cfg.get("channel_ids") or {}
    found, missing = match_channels(dialogs, wanted, ids)
    renamed = [(w, d.name) for w, d in found if d.name != w]
    for w, new in renamed:
        print(f"ℹ 채널 이름이 바뀌었습니다: '{w}' → '{new}' (같은 방으로 보고 계속 수집)")
    chosen = [d for _, d in found]
    if renamed or any(ids.get(d.name) != d.id for d in chosen):
        cfg["channels"] = [d.name for d in chosen] + missing
        cfg["channel_ids"] = {**{k: v for k, v in ids.items() if k in missing}, **{d.name: d.id for d in chosen}}
        save(CFG, cfg)
    if AUTO:
        save(MISSING, {"missing": missing, "renamed": renamed})
        for w in missing:
            print(f"⚠ '{w}' 채널을 찾지 못해 이번에는 건너뜁니다. tg_collect.bat 을 직접 실행해 다시 고르세요.")
        if not wanted:
            print("⚠ 수집할 채널 설정이 없습니다. tg_collect.bat 을 직접 실행해 고르세요.")
        return chosen
    if PICK or missing or not wanted:
        for w in missing:
            print(f"⚠ '{w}' 채널을 찾지 못했습니다. 아래 목록에서 다시 고르세요.")
        now_ids = {d.id for d in chosen}
        print("\n=== 참여 중인 채널/그룹 (★ = 지금 수집 중) ===")
        for i, d in enumerate(dialogs, 1):
            print(f"{i:3d}. {'★' if d.id in now_ids else ' '} {d.name}")
        if PICK:
            print("\n지금 수집 중인 채널도 계속 받으려면 그 번호까지 함께 적으세요.")
            print("새로 넣는 채널은 지금부터 올라오는 글만 받습니다(지난 글 전체는 받지 않음).")
        nums = ask("\n수집할 채널 번호를 쉼표로 입력 (예: 3,7): ")
        chosen = [dialogs[int(n) - 1] for n in nums.split(",") if n.strip().isdigit() and 0 < int(n) <= len(dialogs)]
        print("\n✅ 선택한 채널: " + ", ".join(d.name for d in chosen) + "\n   (이름이 맞는지 확인하세요. 틀렸으면 이 창을 닫고 다시 실행)")
        cfg["channels"] = [d.name for d in chosen]
        cfg["channel_ids"] = {d.name: d.id for d in chosen}
        save(CFG, cfg)
    save(MISSING, {"missing": [], "renamed": renamed})
    return chosen


async def main():
    DATA.mkdir(exist_ok=True)
    cfg = load(CFG, {})
    if not cfg.get("api_id") or not cfg.get("api_hash"):
        print("my.telegram.org 에서 발급한 값을 입력하세요 (한 번만 묻습니다). 붙여넣기는 마우스 오른쪽 클릭.")
        while True:
            v = ask("api_id (숫자): ")
            if v.isdigit():
                cfg["api_id"] = int(v)
                break
            print("  숫자만 입력하세요.")
        while True:
            v = ask("api_hash (영문+숫자 32자): ")
            if len(v) == 32:
                cfg["api_hash"] = v
                break
            print(f"  길이가 {len(v)}자입니다. 32자를 정확히 붙여넣으세요.")
        save(CFG, cfg)

    client = TelegramClient(str(DATA / "tg_session"), cfg["api_id"], cfg["api_hash"])
    await client.start(  # 첫 실행 시 전화번호·인증코드(·2단계 비밀번호) 입력
        phone=lambda: ask("텔레그램 전화번호 (예: +821012345678): "),
        code_callback=lambda: ask("텔레그램 앱으로 온 인증코드: "),
        password=lambda: ask("2단계 인증 비밀번호 (설정한 경우만): "),
    )
    me = await client.get_me()
    print(f"로그인: {me.first_name or ''} ({me.phone})")

    had_ids = set((cfg.get("channel_ids") or {}).values())
    channels = await pick_channels(client, cfg)
    state = load(STATE, {})
    if not state.get("v2"):  # 사진·링크 알림도 받도록 바뀐 뒤 첫 실행이면 처음부터 다시 받는다
        state = {"v2": True}
    if PICK:
        # 다시 고르기로 새로 넣은 채널은 지금 시점부터만 받는다(채널 지난 글 전량 다운로드 금지 원칙)
        for ch in channels:
            last = getattr(getattr(ch, "message", None), "id", 0) or 0
            if ch.id not in had_ids and str(ch.id) not in state and last:
                state[str(ch.id)] = last
                print(f"＋ 새 채널 '{ch.name}': 지금부터 올라오는 글만 수집합니다.")
        save(STATE, state)
    existing = load(OUT, {"messages": []})
    by_key = {(m.get("channel"), m["id"]): m for m in existing["messages"]}

    def flush():
        msgs = sorted(by_key.values(), key=lambda m: (m["date_unixtime"], m["id"]))
        save(OUT, {"name": "call-verify", "messages": msgs})
        save(STATE, state)
        return len(msgs)

    total_new = 0
    for ch in channels:
        key = str(ch.id)
        min_id = int(state.get(key, 0))
        n = 0
        print(f"{ch.name}: 수집 중...")
        async for m in client.iter_messages(ch.entity, min_id=min_id, reverse=True):
            if n and n % 100 == 0:
                print(f"  {n}건...", end="\r")
                flush()  # 중간에 끊겨도 여기까지는 남는다
            text = m.message or ""
            urls = []
            for ent, val in (m.get_entities_text() or []):
                u = getattr(ent, "url", None) or val
                if isinstance(u, str) and u.startswith("http"):
                    urls.append(u)
            wp = getattr(getattr(m, "web_preview", None), "url", None)
            if wp:
                urls.append(wp)
            has_media = bool(m.photo or m.document)
            if not text and not urls and not has_media:
                continue
            media_path = ""
            if m.photo:  # 사진 알림(캡처 공지)은 나중에 글자 추출(OCR)용으로 로컬에만 저장
                mdir = DATA / "tg_media"
                mdir.mkdir(exist_ok=True)
                try:
                    media_path = str(await m.download_media(file=str(mdir / f"{ch.id}_{m.id}")))
                except Exception as exc:  # 사진 하나 실패해도 수집은 계속
                    print(f"  사진 저장 실패 {m.id}: {exc}")
            by_key[(ch.name, m.id)] = {
                "type": "message",
                "id": m.id,
                "date": m.date.isoformat(),
                "date_unixtime": int(m.date.timestamp()),
                "channel": ch.name,
                "text": text,
                "urls": sorted(set(urls)),
                "has_media": has_media,
                "media": Path(media_path).name if media_path else "",
            }
            state[key] = max(int(state.get(key, 0)), m.id)
            n += 1
        total_new += n
        total = flush()
        print(f"{ch.name}: 새 글 {n}건 (저장됨)")

    print(f"\n합계 {total}건 (신규 {total_new}) → {OUT}")
    print("다음: 이 result.json 을 김이사에게 업로드하거나, node run.mjs parse data/result.json")
    await client.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("중단")
    except Exception as exc:
        print(f"\n✖ 오류: {type(exc).__name__}: {exc}")
        print("이 창을 캡처해서 김이사에게 보내주세요. (지금까지 받은 글은 data/result.json 에 저장돼 있습니다)")
