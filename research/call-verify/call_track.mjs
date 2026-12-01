// 텔레그램 추천 콜 추적 알림(대표 요청 2026-12-01) — 장부(data/ledger.csv)의 텔레그램 쪽 콜(사생팬 알림방·
// 정보 알림 채널로 오는 유튜브 게시판 글)을 관심종목 장부에 '콜' 등급으로 자동으로 올려, watch.mjs 가 10분마다
// 매수가·손절가·목표가 도달을 텔레그램으로 알린다.
//   · 대상: 방송 기록이 아닌 채널(사생팬·게시판·추가한 텔레그램 채널)의 ok=1(종목·손절·목표가 확정)이고 기간이 남은 콜. 게시 후 30일 넘은 콜은 올리지 않는다.
//   · 한 콜 = 한 항목(call_id). 같은 종목의 관심 항목과 섞지 않는다.
//   · 끝: 손절 이탈 / 마지막 목표 도달 / 기간 만료 → 알림 뒤 추적 종료(status closed).
//   콜 원문·가격은 PC data/ 에만 있다. 이 파일은 규칙만 담는다.
import fs from 'node:fs';
import path from 'node:path';
import { DATA } from './watchlist.mjs';

// 텔레그램 쪽 채널: 방송 기록('방송(…)')이 아닌 모든 채널 — 사생팬·유튜브 게시판과, tg_pick 으로 추가한 텔레그램 채널(예: 스윙관점방)
export const isTrackChannel = (ch) => Boolean(ch) && !/^방송/.test(ch);
const MAX_AGE_DAYS = 30;

export function readCsv(file) {
  if (!fs.existsSync(file)) return [];
  const src = fs.readFileSync(file, 'utf8').replace(/^﻿/, '');
  const rows = [];
  let row = [];
  let cell = '';
  let inQ = false;
  for (let i = 0; i < src.length; i++) {
    const ch = src[i];
    if (inQ) {
      if (ch === '"' && src[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') inQ = false;
      else cell += ch;
    } else if (ch === '"') inQ = true;
    else if (ch === ',') { row.push(cell); cell = ''; } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && src[i + 1] === '\n') i++;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [head, ...body] = rows.filter((r) => r.some((c) => c !== ''));
  return head ? body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? '']))) : [];
}

const num = (v) => (v === '' || v == null ? null : Number(v));

// 장부 행 → 추적 항목(대상이 아니면 null)
export function callItem(r, nowSec = Date.now() / 1000) {
  if (r.ok !== '1' || !isTrackChannel(r.channel) || !r.market || !r.symbol) return null;
  const t = Number(r.t_post_unix);
  const days = Number(r.horizon_days) || 14;
  const sl = num(r.sl);
  const tps = [r.tp1, r.tp2, r.tp3].map(num).filter((x) => x > 0);
  if (!(t > 0) || !(sl > 0) || !tps.length) return null;
  if (nowSec - t > MAX_AGE_DAYS * 86400 || nowSec > t + days * 86400) return null;
  const symbol = r.market === 'KRX' && /^\d{1,6}$/.test(r.symbol) ? r.symbol.padStart(6, '0') : r.symbol;
  const entry = num(r.entry);
  return {
    call_id: r.id,
    name: r.name,
    tier: '콜',
    market: r.market,
    symbol,
    status: 'active',
    source: `콜 ${r.channel}`,
    note: `${r.t_post_kst} ${r.channel}`,
    buy: r.entry_mode === 'PRICE' && entry > 0 ? [entry, entry] : undefined,
    filled: !(r.entry_mode === 'PRICE' && entry > 0), // 현재가 매수 콜은 처음부터 보유로 본다
    stop: [sl],
    targets: [...new Set(tps)].sort((a, b) => a - b),
    expires_at: new Date((t + days * 86400) * 1000).toISOString(),
    added_at: new Date().toISOString(),
    mentions: 0,
  };
}

// 장부와 맞추기: 새 콜은 올리고, 기간이 끝난 콜은 닫는다. 돌려주는 값: { added: [...], expired: [...] }
export function syncCalls(w, rows, nowSec = Date.now() / 1000) {
  const added = [];
  const expired = [];
  for (const r of rows) {
    if (w.items.some((x) => x.call_id === r.id)) continue;
    const it = callItem(r, nowSec);
    if (!it) continue;
    w.items.push(it);
    added.push(it);
  }
  for (const it of w.items) {
    if (!it.call_id || it.status === 'closed') continue;
    if (it.expires_at && Date.parse(it.expires_at) / 1000 < nowSec) {
      it.status = 'closed';
      it.closed_reason = '기간 만료';
      it.closed_at = new Date(nowSec * 1000).toISOString();
      expired.push(it);
    }
  }
  return { added, expired };
}

// 가격 판정 뒤 콜 상태 정리 — 켜진 조건(conds)을 보고 체결·종료를 기록한다. 종료되면 사유 문자열.
export function advanceCall(it, conds, nowIso = new Date().toISOString()) {
  if (!it.call_id) return null;
  if (!it.filled && conds.some((c) => c.key === 'buy')) { it.filled = true; it.filled_at = nowIso; }
  let why = null;
  if (conds.some((c) => c.key.startsWith('stop:'))) why = it.filled ? '손절' : '매수 전 손절가 이탈';
  else if (it.filled && conds.some((c) => c.key === `tp:${it.targets[it.targets.length - 1]}`)) why = '최종 목표 도달';
  if (why) { it.status = 'closed'; it.closed_reason = why; it.closed_at = nowIso; }
  return why;
}

export function loadLedger() {
  const f = path.join(DATA, fs.existsSync(path.join(DATA, 'ledger.csv')) ? 'ledger.csv' : 'ledger.draft.csv');
  return readCsv(f);
}
