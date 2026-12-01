// 방송 타점 직접 기록 — 대표가 방송을 보며 텔레그램 봇에 한 줄로 보내면, 즉시 해석해 답장하고 data/live_calls.json 에 쌓는다.
//   형식: 종목  [진입가|현재가]  매수  손절 N  목표 N [N]  [기간]  [손절기준]
//   예:   삼성전자 7만 매수 손절 6.8만 목표 7.5만 8만 2주
//         에코프로 현재가 매수 손절 12만 목표 15만 일봉종가
//         비트코인 9500만 아래 매수 손절 9000만 목표 1억 1주 1시간종가
//   취소: "취소" 또는 "취소 <종목>" → 직전(또는 그 종목의 마지막) 기록을 무효 처리
//   실행: node live.mjs --once            (밀린 메시지만 처리하고 종료 — 매일/매주 배치에서)
//         node live.mjs --minutes 130     (방송 시간대에 계속 대기하며 즉시 답장 — 작업 스케줄러)
//   시각은 텔레그램 서버 시각(정확). 검증 규칙은 config.mjs 그대로, 여기서는 해석·기록만 한다.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { RULES } from './config.mjs';
import { parseCall } from './lib.mjs';
import { addAlias, loadUserAliases, parseAliasCommand, removeAlias } from './aliases.mjs';
import { HELP as WATCH_HELP, describe, loadWatch, parseWatchCommand, removeItem, saveWatch, upsertItem } from './watchlist.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DATA = path.join(HERE, 'data');
const CHANNEL = '방송(직접 기록)';
const FILE = path.join(DATA, 'live_calls.json');
const STATE = path.join(DATA, 'live_state.json');

const readJson = (f, d) => (fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : d);
const kst = (sec) => new Date((sec + 9 * 3600) * 1000).toISOString().replace('T', ' ').slice(0, 16);

// ── 종목 찾기(markets.bat 이 받아둔 목록) ──
export function makeLookup() {
  const upbit = readJson(path.join(DATA, 'upbit_markets.json'), {});
  const krx = readJson(path.join(DATA, 'krx_list.json'), {});
  const alias = { 비트: '비트코인', 비코: '비트코인', 이더: '이더리움', 도지: '도지코인', 솔: '솔라나', 하이닉스: 'SK하이닉스', 삼전: '삼성전자', 현차: '현대차' };
  for (const k of Object.keys(upbit)) { const m = k.match(/^(.+?)\((.+)\)$/); if (m) { alias[m[1]] = k; alias[m[2]] = k; } }
  Object.assign(alias, loadUserAliases()); // 대표가 봇으로 등록한 별칭(data/aliases.json)이 우선
  // 공식 이름 찾기: 별칭 → "LG 전자"처럼 영문 뒤 띄어쓰기 붙이기 → 영문 대소문자 무시("ht로보틱스" → HT로보틱스)
  const squeeze = (s) => String(s).replace(/([A-Za-z0-9&])\s+(?=[가-힣])/g, '$1');
  const official = (raw) => {
    const n = alias[raw] ?? alias[squeeze(raw)] ?? squeeze(raw);
    if (upbit[n] || krx[n] || !/[a-z]/i.test(n)) return n;
    const same = (k) => k.toUpperCase() === n.toUpperCase();
    return Object.keys(upbit).find(same) ?? Object.keys(krx).find(same) ?? n;
  };
  const fn = (raw) => {
    const name = official(raw);
    if (!name) return null;
    if (/^\d[0-9A-Z]{5}$/.test(name)) return ['KRX', name]; // 2024년 이후 신규 상장은 영문 섞인 코드(예: 0126Z0)
    if (upbit[name]) return ['UPBIT', upbit[name]];
    if (krx[name]) return ['KRX', krx[name]];
    // 직접 입력한 이름은 줄임말("엑시" → 엑시인피니티)만 허용. 반대 방향("테스트종목" → 테스)은 오인이라 쓰지 않는다.
    const up = Object.keys(upbit).filter((k) => k.startsWith(name));
    if (up.length === 1) return ['UPBIT', upbit[up[0]]];
    const kr = Object.keys(krx).filter((k) => k.startsWith(name));
    if (kr.length === 1) return ['KRX', krx[kr[0]]];
    return null;
  };
  fn.canonical = official; // 별칭·띄어쓰기·대소문자 차이면 공식 이름으로
  return fn;
}

// ── 한 줄 해석: 첫 단어 = 종목명(확정), 나머지는 콜 파서 ──
export function interpret(text, lookup = () => null, now = Date.now()) {
  const t = String(text).trim();
  const cancel = t.match(/^취소(?:\s+(\S+))?$/);
  if (cancel) return { kind: 'cancel', name: cancel[1] ?? null };
  const wc = parseWatchCommand(t); // 관심종목 장부(검증 원장과 별개)
  if (wc) return wc;
  const al = parseAliasCommand(t);
  if (al) return al;
  // 소급 기록: "@11/20 11:26" (또는 "@11/20") — 방송·회원방에서 이미 나온 콜을 늦게 적을 때 원래 시각으로 기록한다.
  //   늦게 적은 시각으로 기록하면 그사이 움직임을 알고 고른 셈이 되어 검증이 왜곡된다. 최근 30일 안, 지금보다 과거만 허용.
  let backdate = null;
  let body = t;
  const bd = t.match(/@\s*(\d{1,2})\/(\d{1,2})(?:\s+(\d{1,2}):(\d{2}))?/);
  if (bd) {
    body = t.replace(bd[0], ' ').replace(/\s+/g, ' ').trim();
    const nowSec = Math.floor(now / 1000);
    const y = new Date(now + 9 * 3600000).getUTCFullYear();
    let sec = Math.floor(Date.UTC(y, Number(bd[1]) - 1, Number(bd[2]), Number(bd[3] ?? 9), Number(bd[4] ?? 0)) / 1000) - 9 * 3600;
    if (sec > nowSec) sec = Math.floor(Date.UTC(y - 1, Number(bd[1]) - 1, Number(bd[2]), Number(bd[3] ?? 9), Number(bd[4] ?? 0)) / 1000) - 9 * 3600; // 연초에 작년 날짜
    if (!(sec <= nowSec && nowSec - sec <= 30 * 86400)) return { kind: 'backdate-bad' };
    backdate = sec;
  }
  const words = body.split(/\s+/);
  if (words.length < 2) return { kind: 'ignore' };
  const typed = words[0].replace(/^#/, '');
  const name = typeof lookup.canonical === 'function' ? lookup.canonical(typed) : typed; // 별칭이면 공식 이름으로 기록
  const rest = words.slice(1).join(' ');
  if (!/(매수|진입)/.test(rest) || !/(손절|컷|스탑)/.test(rest)) return { kind: 'ignore' };
  const p = parseCall(rest, RULES);
  p.name = name;
  p.flags = p.flags.filter((f) => f !== '종목명 없음');
  const hit = lookup(name);
  const fmt = (x) => (x == null ? '-' : x.toLocaleString('ko-KR'));
  const lines = [];
  if (p.ok) {
    lines.push(`✅ 기록: ${name}${name !== typed ? ` (별칭 ${typed})` : ''}${hit ? ` (${hit[0] === 'UPBIT' ? '업비트 ' : '국내주식 '}${hit[1]})` : ' (종목코드 미확인 → 검토 필요. "별칭 ' + typed + '=공식이름" 으로 등록 가능)'}`);
    lines.push(`진입 ${p.entryMode === 'MARKET' ? '현재가' : fmt(p.entry)} · 손절 ${fmt(p.sl)} (${p.stopBasis === 'CLOSE' ? `${p.stopHours === 24 ? '일봉' : p.stopHours + '시간'} 종가` : '터치'}) · 목표 ${p.tps.map((x) => fmt(x.price)).join('/')} · ${p.horizonDays}일`);
    const warn = p.flags.filter((f) => !/기본값|터치 적용/.test(f));
    if (warn.length) lines.push(`⚠ ${warn.join(' / ')}`);
    lines.push('틀렸으면 "취소" 후 다시 보내세요.');
  } else {
    lines.push(`❌ 검증 제외로 기록: ${name} — ${p.flags.filter((f) => /없음|이상|미지원/.test(f)).join(' / ') || '형식 확인'}`);
    lines.push('형식: 종목 [진입가|현재가] 매수 손절 N 목표 N [N] [기간]');
  }
  if (backdate) lines.splice(1, 0, `🕘 원래 시각으로 소급 기록: ${kst(backdate)}`);
  return { kind: 'call', name, parsed: p, hit, backdate, body, reply: lines.join('\n') };
}

// ── 기록 파일(run.mjs parse 가 읽는 텔레그램 내보내기 형식) ──
function appendCall(msg, res, channel = CHANNEL) {
  const j = readJson(FILE, { name: CHANNEL, messages: [] });
  j.messages.push({
    id: `live${msg.message_id}`, type: 'message', channel, date_precision: 'exact',
    date: new Date((res.backdate ?? msg.date) * 1000).toISOString(), date_unixtime: String(res.backdate ?? msg.date),
    name: res.name, text: res.backdate ? res.body : msg.text, ok_hint: res.parsed.ok ? 1 : 0, // 소급 표기(@날짜)는 본문에서 뺀다 — 가격으로 오인 방지
    ...(res.backdate ? { backdated: true, sent_at: new Date(msg.date * 1000).toISOString() } : {}),
  });
  fs.writeFileSync(FILE, JSON.stringify(j, null, 1));
}
function cancelCall(name) {
  const j = readJson(FILE, { name: CHANNEL, messages: [] });
  for (let i = j.messages.length - 1; i >= 0; i--) {
    const m = j.messages[i];
    if (m.type !== 'message') continue;
    if (name && m.name !== name) continue;
    j.messages[i] = { ...m, type: 'cancelled', cancelled_at: new Date().toISOString() };
    fs.writeFileSync(FILE, JSON.stringify(j, null, 1));
    return m;
  }
  return null;
}

// ── 텔레그램 봇 API ──
function botCfg() {
  const c = readJson(path.join(DATA, 'tg_bot.json'), null);
  if (!c?.token) { console.log('data/tg_bot.json 이 없습니다. setup_bot.bat 을 먼저 실행하세요.'); process.exit(1); }
  return c;
}
// 봇 진단(토큰은 출력하지 않음): 봇 이름·웹훅·대기 메시지 수를 로그에 남긴다 — 메시지가 안 들어올 때 PowerShell 없이 원인을 좁히기 위해.
// 방송 대기(--minutes) 시작 때는 설정한 대화방에 시작 알림을 보내, 대표가 '이 대화방'에 답하면 되도록 한다.
async function diagnose(c, minutes) {
  try {
    const me = await api(c, 'getMe', {});
    const wh = await api(c, 'getWebhookInfo', {});
    console.log(`봇 진단: @${me.username} · 웹훅 ${wh.url ? '설정됨(getUpdates 불가 — 해제 필요)' : '없음'} · 텔레그램 대기 메시지 ${wh.pending_update_count ?? 0}건${wh.last_error_message ? ` · 최근 오류 ${wh.last_error_message}` : ''}`);
    if (minutes) {
      const end = new Date(Date.now() + minutes * 60000 + 9 * 3600000).toISOString().slice(11, 16);
      await api(c, 'sendMessage', { chat_id: c.chat_id, text: `🟢 방송 타점 기록 대기 시작(~${end}). 이 대화방에 보내 주세요.\n예) 종목 현재가 매수 손절 N 목표 N 7일 / 취소 종목 / 별칭` });
    }
  } catch (e) {
    console.log(`봇 진단 실패: ${e.message}`);
  }
}

async function api(c, method, params) {
  // 응답이 영영 안 오면(절전·네트워크 끊김) 봇이 멈춘 채 남는다 → 긴 대기(getUpdates 50초)보다 조금 길게 기다리고 끊어 다시 시도
  const r = await fetch(`https://api.telegram.org/bot${c.token}/${method}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(params ?? {}),
    signal: AbortSignal.timeout(method === 'getUpdates' ? 75000 : 30000),
  });
  const j = await r.json();
  if (!j.ok) throw new Error(`${method}: ${j.description}`);
  return j.result;
}

// 다른 스크립트(extract_rules.mjs)가 같은 봇으로 요약을 보낼 때 쓴다. 봇 미설정이면 false.
export async function notifyText(text) {
  const c = readJson(path.join(DATA, 'tg_bot.json'), null);
  if (!c?.token) return false;
  await api(c, 'sendMessage', { chat_id: c.chat_id, text: text.slice(0, 4000) });
  return true;
}

export async function handleUpdate(u, ctx) {
  const msg = u.message;
  if (!msg?.text) return;
  if (String(msg.chat?.id) !== String(ctx.chatId)) {
    // 설정한 대화방이 아닌 곳(다른 사람·그룹)에서 온 메시지 — 내용은 남기지 않고 어디서 왔는지만 기록(봇 진단용)
    console.log(`다른 대화방 메시지 무시: chat ${msg.chat?.id} (${msg.chat?.type ?? '?'}) — 설정 chat_id ${ctx.chatId}`);
    return;
  }
  // 한 메시지에 여러 줄(별칭 두 개, 콜 두 개)을 보내면 줄마다 따로 처리한다. 한 줄이면 그대로.
  const lines = String(msg.text).split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  if (lines.length <= 1) return handleLine(msg, ctx);
  for (let i = 0; i < lines.length; i++) await handleLine({ ...msg, text: lines[i], message_id: `${msg.message_id}_${i + 1}` }, ctx);
}

// 관심종목 명령 처리 → 답장 문구. ctx.watchFile 은 시험용(기본 data/watchlist.json)
export function handleWatch(res, ctx) {
  const file = ctx.watchFile;
  const w = loadWatch(file);
  const active = w.items.filter((x) => x.status !== 'closed');
  const pick = (ids) => (ids === 'all' ? w.candidates.slice() : w.candidates.filter((c) => ids.includes(c.id)));
  switch (res.kind) {
    case 'watch-help': return WATCH_HELP;
    case 'watch-list': {
      if (!active.length) return `관심종목이 없습니다.\n${WATCH_HELP}`;
      const rows = [];
      for (const t of ['장투', '대기', '관심']) {
        const g = active.filter((x) => x.tier === t);
        if (g.length) rows.push(`[${t}] ${g.length}개`, ...g.map((x) => '· ' + describe(x).replace(` [${t}]`, '')));
      }
      return `⭐ 관심종목 ${active.length}개${w.candidates.length ? ` (승인 대기 후보 ${w.candidates.length}건: "관심 후보")` : ''}\n${rows.join('\n')}`;
    }
    case 'watch-cands':
      return w.candidates.length
        ? `⭐ 강조 후보 ${w.candidates.length}건 — 승인: 관심 승인 번호 [매수 …] / 관심 승인 전부, 버림: 관심 버림 번호\n${w.candidates.map((c) => `#${c.id} ${describe(c)} · ${c.src} ${c.date} ×${c.count}`).join('\n')}`
        : '승인 대기 중인 강조 후보가 없습니다.';
    case 'watch-del': {
      const name = ctx.lookup.canonical ? ctx.lookup.canonical(res.name) : res.name;
      const it = removeItem(w, name);
      if (it) saveWatch(w, file);
      return it ? `🗑 관심종목 종료: ${name} (기록은 남고 알림만 멈춥니다)` : `관심종목에 ${name} 이(가) 없습니다.`;
    }
    case 'watch-drop': {
      const drop = new Set(pick(res.ids).map((c) => c.id));
      w.candidates = w.candidates.filter((c) => !drop.has(c.id));
      saveWatch(w, file);
      return drop.size ? `🗑 후보 ${drop.size}건 버림` : '해당 번호의 후보가 없습니다. "관심 후보"로 번호를 확인하세요.';
    }
    case 'watch-approve': {
      const got = pick(res.ids);
      if (!got.length) return '해당 번호의 후보가 없습니다. "관심 후보"로 번호를 확인하세요.';
      const one = got.length === 1;
      const lines = got.map((c) => {
        const levels = { ...['buy', 'stop', 'line', 'targets', 'breakout'].reduce((o, k) => (c[k] ? { ...o, [k]: c[k] } : o), {}), ...(one ? res.levels : {}) };
        const it = upsertItem(w, { name: c.name, tier: (one && res.tier) || c.tier, levels, hit: c.market ? [c.market, c.symbol] : ctx.lookup(c.name), source: c.src });
        it.mentions = (it.mentions || 0) + (c.count || 1);
        it.last_emphasis = c.date;
        return '· ' + describe(it);
      });
      const done = new Set(got.map((c) => c.id));
      w.candidates = w.candidates.filter((c) => !done.has(c.id));
      saveWatch(w, file);
      return `✅ 관심종목 등록 ${got.length}건\n${lines.join('\n')}${got.some((c) => !c.buy && !c.line && !c.breakout) && !one ? '\n가격이 없는 종목은 알림 없이 추적만 합니다. 가격을 넣으려면: 관심 종목 매수 …' : ''}`;
    }
    case 'watch-add': {
      const name = ctx.lookup.canonical ? ctx.lookup.canonical(res.name) : res.name;
      const hit = ctx.lookup(name);
      const it = upsertItem(w, { name, tier: res.tier, levels: res.levels, hit });
      saveWatch(w, file);
      const noPrice = !it.buy && !it.line && !it.breakout && !it.stop && !it.targets;
      return `⭐ 관심종목 ${describe(it)}${hit ? ` (${hit[0] === 'UPBIT' ? '업비트' : '국내주식'} ${hit[1]})` : `\n⚠ "${name}" 종목코드를 못 찾아 가격 알림을 못 보냅니다. 공식 이름으로 다시 보내거나 "별칭 ${res.name}=공식이름" 등록`}${noPrice ? '\n가격 없이 추적만 합니다(알림 없음).' : ''}`;
    }
    default: return WATCH_HELP;
  }
}

async function handleLine(msg, ctx) {
  const res = interpret(msg.text, ctx.lookup);
  if (res.kind === 'ignore') return;
  if (res.kind === 'backdate-bad') { await ctx.reply('소급 시각은 최근 30일 안의 과거만 됩니다. 예) 종목 1000 매수 손절 900 목표 1200 7일 @11/20 11:26'); return; }
  if (res.kind === 'cancel') {
    const m = cancelCall(res.name);
    await ctx.reply(m ? `↩ 취소: ${kst(Number(m.date_unixtime))} ${m.name}` : '취소할 기록이 없습니다.');
    return;
  }
  if (res.kind.startsWith('watch-')) {
    const text = handleWatch(res, ctx);
    console.log(`[${kst(msg.date)}] 관심종목 ${res.kind}${res.name ? ' ' + res.name : ''}`);
    await ctx.reply(text);
    return;
  }
  if (res.kind === 'alias-list') {
    const a = loadUserAliases();
    const rows = Object.entries(a).map(([k, v]) => `${k} → ${v}`);
    await ctx.reply(rows.length ? `📒 별칭 ${rows.length}개\n${rows.join('\n')}` : '등록된 별칭이 없습니다. 예: 별칭 저스택=제이스텍');
    return;
  }
  if (res.kind === 'alias-help') {
    await ctx.reply('형식: 별칭 들리는이름=공식이름   (삭제: 별칭 삭제 들리는이름, 목록: 별칭)');
    return;
  }
  if (res.kind === 'alias-del') {
    const had = removeAlias(res.from);
    console.log(`[${kst(msg.date)}] 별칭 삭제: ${res.from}${had ? '' : ' (없음)'}`);
    ctx.lookup = makeLookup();
    await ctx.reply(had ? `🗑 별칭 삭제: ${res.from}` : `별칭 ${res.from} 이(가) 없습니다.`);
    return;
  }
  if (res.kind === 'alias-add') {
    const hit = ctx.lookup(res.to);
    addAlias(res.from, res.to);
    console.log(`[${kst(msg.date)}] 별칭 등록: ${res.from} → ${res.to}${hit ? ` (${hit[0]} ${hit[1]})` : ' (종목 목록에 없음)'}`);
    ctx.lookup = makeLookup();
    await ctx.reply(hit
      ? `📒 별칭 등록: ${res.from} → ${res.to} (${hit[0] === 'UPBIT' ? '업비트 ' : '국내주식 '}${hit[1]})\n지난 방송 자막도 다음 실행 때 이 별칭으로 다시 뽑습니다.`
      : `📒 별칭 등록: ${res.from} → ${res.to}\n⚠ "${res.to}" 은(는) 종목 목록에서 못 찾았습니다. 공식 종목명(예: 제이스텍)인지 확인해 주세요.`);
    return;
  }
  appendCall(msg, res, ctx.channel);
  console.log(`[${kst(msg.date)}] ${res.name}: ${res.parsed.ok ? 'OK' : '제외'}`);
  await ctx.reply(res.reply);
}

async function main() {
  const args = process.argv.slice(2);
  await runBot(Number(args[args.indexOf('--minutes') + 1]) || 0);
}

// minutes=0: 밀린 메시지만 처리하고 끝(watch.mjs 가 장중 10분마다 불러 관심종목 명령에 빨리 답한다)
export async function runBot(minutes = 0) {
  const c = botCfg();
  const lookup = makeLookup();
  const ctx = { chatId: c.chat_id, lookup, reply: (text) => api(c, 'sendMessage', { chat_id: c.chat_id, text }) };
  const state = readJson(STATE, { offset: 0 });
  const until = Date.now() + minutes * 60000;
  fs.mkdirSync(DATA, { recursive: true });
  console.log(`live.mjs ${minutes ? `${minutes}분 대기` : '밀린 메시지 처리'} 시작 (offset ${state.offset})`);
  await diagnose(c, minutes);
  do {
    let updates;
    try {
      updates = await api(c, 'getUpdates', { offset: state.offset, timeout: minutes ? 50 : 0, allowed_updates: ['message'] });
    } catch (e) {
      console.log(`getUpdates 실패: ${e.message}`);
      if (!minutes) break;
      await new Promise((r) => setTimeout(r, 15000));
      continue;
    }
    for (const u of updates) {
      try { await handleUpdate(u, ctx); } catch (e) { console.log(`처리 실패(update ${u.update_id}): ${e.message}`); }
      state.offset = u.update_id + 1;
      fs.writeFileSync(STATE, JSON.stringify(state));
    }
    if (!minutes && !updates.length) break;
  } while (Date.now() < until);
  console.log('live.mjs 끝');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((e) => { console.log(`✖ ${e.message}`); process.exit(1); });
}
