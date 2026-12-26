'use strict'
/* Lucide icons v0.468.0
ISC License

Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2022 as part of Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2022.

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
*/
const icons = {
  "PanelLeft": "<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/><path d=\"M9 3v18\"/>",
  "Search": "<circle cx=\"11\" cy=\"11\" r=\"8\"/><path d=\"m21 21-4.3-4.3\"/>",
  "Plus": "<path d=\"M5 12h14\"/><path d=\"M12 5v14\"/>",
  "SquarePen": "<path d=\"M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7\"/><path d=\"M18.375 2.625a1 1 0 0 1 3 3l-9.013 9.014a2 2 0 0 1-.853.505l-2.873.84a.5.5 0 0 1-.62-.62l.84-2.873a2 2 0 0 1 .506-.852z\"/>",
  "BookOpen": "<path d=\"M12 7v14\"/><path d=\"M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z\"/>",
  "Bookmark": "<path d=\"m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z\"/>",
  "ListChecks": "<path d=\"m3 17 2 2 4-4\"/><path d=\"m3 7 2 2 4-4\"/><path d=\"M13 6h8\"/><path d=\"M13 12h8\"/><path d=\"M13 18h8\"/>",
  "ListFilter": "<path d=\"M3 6h18\"/><path d=\"M7 12h10\"/><path d=\"M10 18h4\"/>",
  "Activity": "<path d=\"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2\"/>",
  "ChevronDown": "<path d=\"m6 9 6 6 6-6\"/>",
  "ChevronRight": "<path d=\"m9 18 6-6-6-6\"/>",
  "ArrowRight": "<path d=\"M5 12h14\"/><path d=\"m12 5 7 7-7 7\"/>",
  "ArrowUp": "<path d=\"m5 12 7-7 7 7\"/><path d=\"M12 19V5\"/>",
  "ArrowUpRight": "<path d=\"M7 7h10v10\"/><path d=\"M7 17 17 7\"/>",
  "Check": "<path d=\"M20 6 9 17l-5-5\"/>",
  "CircleCheck": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"m9 12 2 2 4-4\"/>",
  "CirclePause": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><line x1=\"10\" x2=\"10\" y1=\"15\" y2=\"9\"/><line x1=\"14\" x2=\"14\" y1=\"15\" y2=\"9\"/>",
  "CirclePlay": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><polygon points=\"10 8 16 12 10 16 10 8\"/>",
  "Clock3": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><polyline points=\"12 6 12 12 16.5 12\"/>",
  "RefreshCw": "<path d=\"M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8\"/><path d=\"M21 3v5h-5\"/><path d=\"M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16\"/><path d=\"M8 16H3v5\"/>",
  "LoaderCircle": "<path d=\"M21 12a9 9 0 1 1-6.219-8.56\"/>",
  "CircleDot": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><circle cx=\"12\" cy=\"12\" r=\"1\"/>",
  "Monitor": "<rect width=\"20\" height=\"14\" x=\"2\" y=\"3\" rx=\"2\"/><line x1=\"8\" x2=\"16\" y1=\"21\" y2=\"21\"/><line x1=\"12\" x2=\"12\" y1=\"17\" y2=\"21\"/>",
  "Laptop": "<path d=\"M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.28 2.55a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45L4 16\"/>",
  "Server": "<rect width=\"20\" height=\"8\" x=\"2\" y=\"2\" rx=\"2\" ry=\"2\"/><rect width=\"20\" height=\"8\" x=\"2\" y=\"14\" rx=\"2\" ry=\"2\"/><line x1=\"6\" x2=\"6.01\" y1=\"6\" y2=\"6\"/><line x1=\"6\" x2=\"6.01\" y1=\"18\" y2=\"18\"/>",
  "Cpu": "<rect width=\"16\" height=\"16\" x=\"4\" y=\"4\" rx=\"2\"/><rect width=\"6\" height=\"6\" x=\"9\" y=\"9\" rx=\"1\"/><path d=\"M15 2v2\"/><path d=\"M15 20v2\"/><path d=\"M2 15h2\"/><path d=\"M2 9h2\"/><path d=\"M20 15h2\"/><path d=\"M20 9h2\"/><path d=\"M9 2v2\"/><path d=\"M9 20v2\"/>",
  "WifiOff": "<path d=\"M12 20h.01\"/><path d=\"M8.5 16.429a5 5 0 0 1 7 0\"/><path d=\"M5 12.859a10 10 0 0 1 5.17-2.69\"/><path d=\"M19 12.859a10 10 0 0 0-2.007-1.523\"/><path d=\"M2 8.82a15 15 0 0 1 4.177-2.643\"/><path d=\"M22 8.82a15 15 0 0 0-11.288-3.764\"/><path d=\"m2 2 20 20\"/>",
  "Link2": "<path d=\"M9 17H7A5 5 0 0 1 7 7h2\"/><path d=\"M15 7h2a5 5 0 1 1 0 10h-2\"/><line x1=\"8\" x2=\"16\" y1=\"12\" y2=\"12\"/>",
  "X": "<path d=\"M18 6 6 18\"/><path d=\"m6 6 12 12\"/>",
  "Copy": "<rect width=\"14\" height=\"14\" x=\"8\" y=\"8\" rx=\"2\" ry=\"2\"/><path d=\"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2\"/>",
  "Trash2": "<path d=\"M3 6h18\"/><path d=\"M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6\"/><path d=\"M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2\"/><line x1=\"10\" x2=\"10\" y1=\"11\" y2=\"17\"/><line x1=\"14\" x2=\"14\" y1=\"11\" y2=\"17\"/>",
  "Bot": "<path d=\"M12 8V4H8\"/><rect width=\"16\" height=\"12\" x=\"4\" y=\"8\" rx=\"2\"/><path d=\"M2 14h2\"/><path d=\"M20 14h2\"/><path d=\"M15 13v2\"/><path d=\"M9 13v2\"/>",
  "UsersRound": "<path d=\"M18 21a8 8 0 0 0-16 0\"/><circle cx=\"10\" cy=\"8\" r=\"5\"/><path d=\"M22 20c0-3.37-2-6.5-4-8a5 5 0 0 0-.45-8.3\"/>",
  "UserPlus": "<path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\"/><circle cx=\"9\" cy=\"7\" r=\"4\"/><line x1=\"19\" x2=\"19\" y1=\"8\" y2=\"14\"/><line x1=\"22\" x2=\"16\" y1=\"11\" y2=\"11\"/>",
  "MessageCircle": "<path d=\"M7.9 20A9 9 0 1 0 4 16.1L2 22Z\"/>",
  "MessagesSquare": "<path d=\"M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z\"/><path d=\"M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1\"/>",
  "Lock": "<rect width=\"18\" height=\"11\" x=\"3\" y=\"11\" rx=\"2\" ry=\"2\"/><path d=\"M7 11V7a5 5 0 0 1 10 0v4\"/>",
  "Pencil": "<path d=\"M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z\"/><path d=\"m15 5 4 4\"/>",
  "Folder": "<path d=\"M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z\"/>",
  "FolderOpen": "<path d=\"m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2\"/>",
  "FolderPlus": "<path d=\"M12 10v6\"/><path d=\"M9 13h6\"/><path d=\"M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z\"/>",
  "Gauge": "<path d=\"m12 14 4-4\"/><path d=\"M3.34 19a10 10 0 1 1 17.32 0\"/>",
  "ListTree": "<path d=\"M21 12h-8\"/><path d=\"M21 6H8\"/><path d=\"M21 18h-8\"/><path d=\"M3 6v4c0 1.1.9 2 2 2h3\"/><path d=\"M3 10v6c0 1.1.9 2 2 2h3\"/>",
  "ShieldCheck": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/><path d=\"m9 12 2 2 4-4\"/>",
  "AlertCircle": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><line x1=\"12\" x2=\"12\" y1=\"8\" y2=\"12\"/><line x1=\"12\" x2=\"12.01\" y1=\"16\" y2=\"16\"/>",
  "Timer": "<line x1=\"10\" x2=\"14\" y1=\"2\" y2=\"2\"/><line x1=\"12\" x2=\"15\" y1=\"14\" y2=\"11\"/><circle cx=\"12\" cy=\"14\" r=\"8\"/>",
  "Eye": "<path d=\"M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0\"/><circle cx=\"12\" cy=\"12\" r=\"3\"/>",
  "CircleStop": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><rect x=\"9\" y=\"9\" width=\"6\" height=\"6\" rx=\"1\"/>",
  "ExternalLink": "<path d=\"M15 3h6v6\"/><path d=\"M10 14 21 3\"/><path d=\"M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6\"/>",
  "Info": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"M12 16v-4\"/><path d=\"M12 8h.01\"/>",
  "XCircle": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"m15 9-6 6\"/><path d=\"m9 9 6 6\"/>",
  "Scan": "<path d=\"M3 7V5a2 2 0 0 1 2-2h2\"/><path d=\"M17 3h2a2 2 0 0 1 2 2v2\"/><path d=\"M21 17v2a2 2 0 0 1-2 2h-2\"/><path d=\"M7 21H5a2 2 0 0 1-2-2v-2\"/>",
  "UserCog": "<circle cx=\"18\" cy=\"15\" r=\"3\"/><circle cx=\"9\" cy=\"7\" r=\"4\"/><path d=\"M10 15H6a4 4 0 0 0-4 4v2\"/><path d=\"m21.7 16.4-.9-.3\"/><path d=\"m15.2 13.9-.9-.3\"/><path d=\"m16.6 18.7.3-.9\"/><path d=\"m19.1 12.2.3-.9\"/><path d=\"m19.6 18.7-.4-1\"/><path d=\"m16.8 12.3-.4-1\"/><path d=\"m14.3 16.6 1-.4\"/><path d=\"m20.7 13.8 1-.4\"/>",
  "SlidersHorizontal": "<line x1=\"21\" x2=\"14\" y1=\"4\" y2=\"4\"/><line x1=\"10\" x2=\"3\" y1=\"4\" y2=\"4\"/><line x1=\"21\" x2=\"12\" y1=\"12\" y2=\"12\"/><line x1=\"8\" x2=\"3\" y1=\"12\" y2=\"12\"/><line x1=\"21\" x2=\"16\" y1=\"20\" y2=\"20\"/><line x1=\"12\" x2=\"3\" y1=\"20\" y2=\"20\"/><line x1=\"14\" x2=\"14\" y1=\"2\" y2=\"6\"/><line x1=\"8\" x2=\"8\" y1=\"10\" y2=\"14\"/><line x1=\"16\" x2=\"16\" y1=\"18\" y2=\"22\"/>",
  "Settings": "<path d=\"M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z\"/><circle cx=\"12\" cy=\"12\" r=\"3\"/>",
  "Settings2": "<path d=\"M20 7h-9\"/><path d=\"M14 17H5\"/><circle cx=\"17\" cy=\"17\" r=\"3\"/><circle cx=\"7\" cy=\"7\" r=\"3\"/>",
  "Bell": "<path d=\"M10.268 21a2 2 0 0 0 3.464 0\"/><path d=\"M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326\"/>",
  "History": "<path d=\"M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8\"/><path d=\"M3 3v5h5\"/><path d=\"M12 7v5l4 2\"/>",
  "ArrowLeftRight": "<path d=\"M8 3 4 7l4 4\"/><path d=\"M4 7h16\"/><path d=\"m16 21 4-4-4-4\"/><path d=\"M20 17H4\"/>",
  "SquareArrowOutUpRight": "<path d=\"M21 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h6\"/><path d=\"m21 3-9 9\"/><path d=\"M15 3h6v6\"/>",
  "GitBranch": "<line x1=\"6\" x2=\"6\" y1=\"3\" y2=\"15\"/><circle cx=\"18\" cy=\"6\" r=\"3\"/><circle cx=\"6\" cy=\"18\" r=\"3\"/><path d=\"M18 9a9 9 0 0 1-9 9\"/>",
  "Send": "<path d=\"M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z\"/><path d=\"m21.854 2.147-10.94 10.939\"/>",
  "EyeOff": "<path d=\"M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49\"/><path d=\"M14.084 14.158a3 3 0 0 1-4.242-4.242\"/><path d=\"M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143\"/><path d=\"m2 2 20 20\"/>",
  "FileText": "<path d=\"M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z\"/><path d=\"M14 2v4a2 2 0 0 0 2 2h4\"/><path d=\"M10 9H8\"/><path d=\"M16 13H8\"/><path d=\"M16 17H8\"/>",
  "Cloud": "<path d=\"M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z\"/>"
}

const CURRENT_VERSION = '0.2.0'
const $ = selector => document.querySelector(selector)
const shell = $('#shell'), sheet = $('#sheet'), scrollArea = $('#scroll')
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const icon = (key, n=17) => `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[key] || icons.CircleDot}</svg>`
const attr = label => label ? `title="${esc(label)}" aria-label="${esc(label)}"` : ''
const btn = (act, body, cls='', label='', extra='') =>
  `<button type="button" data-act="${esc(act)}" class="${cls}" ${attr(label)} ${extra}>${body}</button>`
const ib = (act, glyph, label) => btn(act,icon(glyph),'icon',label)
const trim = text => `<span class="trim">${esc(text)}</span>`
const row = (act, left, title, desc='', right='') => btn(act, left+
  `<span class="slot">${trim(title)}<small class="trim">${esc(desc)}</small></span>`+
  (right||`<span class="caret">${icon('ChevronRight',15)}</span>`),'item',title)
const blank = (glyph, title, action='') => `<div class="blank">${icon(glyph,23)}<p>${esc(title)}</p>${action}</div>`
const section = (title, body, action='') => `<section class="section"><div class="between sectitle"><h2>${esc(title)}</h2>${action}</div><div class="items">${body}</div></section>`
const heading = (title, desc='', right='', left='') => `<div class="heading">${left}<div class="slot"><h1>${esc(title)}</h1>${desc?`<p>${esc(desc)}</p>`:''}</div>${right}</div>`
const when = ts => ts ? new Date(ts*1000).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false}) : ''
const clock = ts => ts ? new Date(ts*1000).toLocaleTimeString('zh-CN',{hour12:false}) : ''
const providers = {local:'离线整理', codex:'Codex', agy:'Antigravity', kimi:'Kimi Code', gemini:'Gemini CLI', api:'API · 付费'}
const names = {queued:['排队中','Clock3'],running:['进行中','LoaderCircle'],cancelling:['停止中','CircleStop'],cancelled:['已停止','CircleStop'],succeeded:['已完成','CircleCheck'],failed:['失败','XCircle'],uncertain:['待核对','AlertCircle']}
const active = r => !!r && ['queued','running','cancelling'].includes(r.status)
const attention = r => ['failed','uncertain'].includes(r.status)
function runStatus(s, compact=false) {
  if (!s) return ''
  const [title, glyph] = names[s] || ['未知','CircleDot']
  return `<span class="status ${esc(s)}" title="${title}" aria-label="${title}">${icon(glyph,compact?14:15)}${compact?'':title}</span>`
}

let db = null, view = {page:'home', id:''}, detail = null, loadingThread = false
let filter = '', treeFilter = '', busy = false, connectionError = '', toastHandle
let dialogTask = null, traceId = '', composing = false, postponed = false
let queryNumber = 0, threadQuery = 0, lastSync = 0, moved = false
const drafts = new Map(), branches = new Map()
const by = (arr, id) => arr.find(x=>x.id===id)
const person = id => by(db.bots, id)
const botName = id => person(id)?.name || '伙伴'
const project = id => by(db.projects, id)
const projectName = id => project(id)?.name || '私聊'
const node = id => by(db.nodes,id)
function nodeTitle(n) {
  if(!n) return ''
  const duplicate=db.nodes.some(other=>other.id!==n.id&&other.name===n.name)
  return (n.name||'未命名设备')+(duplicate?' · '+n.id.slice(-6):'')
}
const titleOf = id => by(db.threads,id)?.title || '对话'
const current = () => view.page==='thread' ? by(db.threads,view.id) : null
const context = () => current()?.project_id || (view.page==='project' ? view.id : view.project_id) || null
const draftId = () => view.page==='thread' ? 't/'+view.id : ['new',view.project_id||'',view.bot_id||'he'].join('/')
const allowed = p => p ? (project(p)?.team || []).filter(person) : db.bots.map(b=>b.id)
const ordered = list => [...list].sort((a,b)=>(b.updated_at||b.created_at)-(a.updated_at||a.created_at))
const matching = tid => ordered(db.runs.filter(r=>r.thread_id===tid))
const latest = tid => { const runs=matching(tid);return runs.find(active)||runs[0] }
const dot = online => `<i class="dot ${online?'connected':''}"></i>`
const avatar = (id, cls='') => `<span aria-hidden="true" class="mark ${id==='he'?'dark':''} ${cls}">${esc([...botName(id)].at(-1))}</span>`
const stamp = (glyph='Folder',cls='') => `<span class="mark proj ${cls}">${icon(glyph,cls==='big'?22:17)}</span>`
const channel = provider => providers[provider] || provider || '未选择'
const online = n => n?.online && !n.revoked
const nodeCount = () => db.nodes.filter(online).length
function routes() {
  return db.nodes.filter(online).flatMap(n=>n.providers.map(provider=>({
    id:n.id+'/'+provider,node_id:n.id,provider,label:nodeTitle(n)+' · '+channel(provider)
  })))
}
// Only an explicit choice can enable routing. Never include it in the defaults.
const autoProviders=['codex','agy','kimi']
function automaticRoutes() {
  return autoProviders.filter(p=>db.routing?.[p]).map(provider=>{
    const {node_id,reason}=db.routing[provider]
    const candidate=node(node_id)
    const preview=online(candidate)&&candidate.providers.includes(provider)?candidate:null
    return {id:'auto/'+provider,node_id:'auto',provider,preview,reason,
      label:'自动选机 · '+channel(provider)}
  })
}
function autoSummary(r) {
  return r.preview?'当前推荐「'+nodeTitle(r.preview)+'」':r.reason||'当前没有可用的 '+channel(r.provider)+' 设备'
}
function draft() {
  const key = draftId()
  if (!drafts.has(key)) {
    const bot = current()?.bot_id || view.bot_id || allowed(context())[0]
    const last = current() && matching(view.id).find(r=>r.kind==='answer')
    const all = routes()
    const chosen = last && last.provider!=='api' && last.node_id!=='auto' ? last.node_id+'/'+last.provider :
      (all.find(r=>r.provider==='local') || all.find(r=>r.provider!=='api'))?.id
    drafts.set(key, {bot_id:bot, route:chosen || '', text:'', reviewer_id:'', use_memory:false, model:last && last.provider!=='api' ? last.model || '' : ''})
  }
  return drafts.get(key)
}
const route = d => (d.route.startsWith('auto/')?automaticRoutes():routes()).find(r=>r.id===d.route)
function toast(text) {
  const box = $('#toast')
  box.hidden = false; box.textContent = text
  clearTimeout(toastHandle)
  toastHandle = setTimeout(()=>{box.hidden=true},4200)
}
function warn(text) {
  const el = $('#sheet .error')
  if (sheet.open && el) { el.textContent=text; el.scrollIntoView?.({block:'nearest'}) }
  else toast(text)
}
function fail(message) { throw new Error(message) }
async function api(path, data) {
  let response
  try {
    response = await fetch('/api/'+path, {
      method:data===undefined?'GET':'POST', credentials:'same-origin',cache:'no-store', redirect:'error',
      headers:{'X-Bros':'1', ...(data===undefined?{}:{'Content-Type':'application/json'})},
      body:data===undefined ? undefined : JSON.stringify(data),
      signal:AbortSignal.timeout(15000)
    })
  } catch {
    fail(data===undefined?'暂时连不上服务器。':'未收到服务器回执。先检查工作进展，确认后再重试。')
  }
  let result
  try { result = await response.json() } catch { fail('回复格式异常，请刷新数据。') }
  if (!response.ok) fail(typeof result.detail==='string' ? result.detail : '请求未成功，请刷新数据。')
  return result
}

function sidebar() {
  const y = $('#tree')?.scrollTop || 0
  const activePage = view.page
  const nav = (id,glyph,text,num='') => btn(id,icon(glyph,18)+`<span class="slot">${text}</span>${num?`<span class="tally">${num}</span>`:''}`,'railrow'+(activePage===id?' active':''))
  const list = ordered(db.threads)
  const choices = [...db.projects.map(p=>p.id),'']
  const blocks = choices.map((p,index)=>{
    const topicList = list.filter(t=>(t.project_id||'')===p && passTree(t))
    if(treeFilter && !topicList.length) return ''
    const open = !!treeFilter || (branches.get(p) ?? (index<2||!p))
    const action = p ? 'project:'+p : 'private'
    return `<div class="branchline">${btn('branch:'+p,icon(open?'ChevronDown':'ChevronRight',14),'icon',open?'折叠':'展开',`aria-expanded="${open}"`)}
    ${btn(action,icon(p?(open?'FolderOpen':'Folder'):'Lock',15)+trim(projectName(p)),'branch'+((p?view.id===p:activePage==='private')?' active':''),projectName(p))}
    ${btn('new:'+p,icon('Plus',15),'icon add','新建'+(p?'项目对话':'私聊'))}</div>
    ${open?`<div class="subtree">${topicList.map(t=>{
      const selected=activePage==='thread' && view.id===t.id, r=latest(t.id)
      return btn('thread:'+t.id,avatar(t.bot_id,'tiny')+`<span class="slot">${trim(t.title)}</span>`+runStatus(r?.status,true),'topic'+(selected?' active':''),t.title+' · '+botName(t.bot_id),selected?'aria-current="page"':'')
    }).join('')||btn('new:'+p,icon('Plus',13)+'开始对话','emptybranch')}</div>`:''}`
  }).join('')
  const team = db.bots.slice(0,4).map(b=>btn('bot:'+b.id,avatar(b.id,'tiny'),'',b.name)).join('')
  $('#rail').innerHTML = `<div class="brand between">${btn('home','<span class="logomark"><i></i><i></i></span>Bros','logo','Bros 首页')}<div class="tools">${ib('search','Search','搜索对话')+ib('create','SquarePen','新建')}</div></div>
  <nav>${nav('home','ListChecks','工作概览',db.runs.filter(active).length)+nav('bots','UsersRound','伙伴')+nav('memory','BookOpen','记忆')}</nav>
  <div class="between sectioncap">项目与对话<div class="tools">${btn('treefilter',esc(treeFilter ? (treeFilter==='run'?'进行中':botName(treeFilter)) : '全部')+icon('ChevronDown',12),'slim','筛选项目与对话')+ib('addProject','Plus','新建项目')}</div></div>
  <div id="tree">${blocks||btn('treefilter','这个范围还没有对话','emptybranch')}</div>
  <div class="railfoot">
  <div class="avatarstrip row">${btn('bots','伙伴'+icon('ChevronRight',13),'people')+team+ib('addBot','Plus','添加伙伴')}</div>
  ${btn('nodes',stamp('Monitor')+`<span class="slot">设备与订阅<small>${dot(nodeCount())}${nodeCount()} 台在线</small></span>`+icon('Settings',16),'railrow'+(activePage==='nodes'?' active':''))}</div>`
  $('#tree').scrollTop=y
}
function passTree(t) {
  if (!treeFilter) return true
  if (treeFilter==='run') return active(latest(t.id))
  return t.bot_id===treeFilter
}
function header() {
  const date = new Date().toLocaleDateString('zh-CN',{month:'long',day:'numeric',weekday:'short'}).replace('周',' · 周')
  const titles = {home:date,bots:'伙伴',memory:'记忆',nodes:'设备与订阅',project:projectName(view.id),bot:botName(view.id),private:'私聊',new:'新对话',thread:titleOf(view.id)}
  const label=titles[view.page]
  const title = current() ? projectName(context())+' · '+label : label
  document.title = (view.page==='home'?'工作概览':label)+' · Bros'
  $('#top').innerHTML=ib('side','PanelLeft','展开或收起侧栏')+`<div class="slot crumb trim" title="${esc(title)}">${esc(title)}</div>`+
    btn('chat:he',avatar('he','tiny')+trim('找'+botName('he')),'talk chooser')+
    btn('create',icon('Plus',16)+'新建','outline chooser')
}
function runRow(r) {
  const t=by(db.threads,r.thread_id)
  const title=(r.kind==='review'?'复核 · ':'')+titleOf(r.thread_id)
  return row('run:'+r.id,avatar(r.bot_id),title,
    [projectName(t?.project_id),botName(r.bot_id),channel(r.provider),when(r.updated_at)].join(' · '),runStatus(r.status))
}
function threadRows(list) {
  return ordered(list).map(t=>row('thread:'+t.id,avatar(t.bot_id),t.title,
    [projectName(t.project_id),botName(t.bot_id),when(t.updated_at)].join(' · '),runStatus(latest(t.id)?.status))).join('')
}
function tabs(items) {
  return `<div class="tabs">${items.map(([key,title])=>btn('filter:'+key,esc(title),filter===key?'active':'','',`aria-pressed="${filter===key}"`)).join('')}</div>`
}
function joinGuide(join) {
  if(join?.mode==='ssh') return {
    mac:true,title:'SSH 自动接入',
    intro:'新 Mac 需能通过 SSH 密钥登录本机。安装后会自动维护隧道。',
    help:'请确保两台 Mac 在同一局域网，新 Mac 已安装 Git 和 uv，并能通过 SSH 密钥登录此主机。在新 Mac 的终端运行下方命令。Bros 会自动维护隧道，无需手动转发。'
  }
  if(join?.mode==='lan') return {
    mac:true,title:'局域网接入',intro:'在新 Mac 上先运行安装命令。',
    help:'请先安装 Git 和 uv，再把命令粘贴到新 Mac 的终端。默认使用主机名，接入后会在登录时启动。'
  }
  return {
    mac:false,title:'本机与 SSH 接入',intro:'远程设备需要先配置 SSH 隧道。',
    help:'在已安装 Bros 的电脑上启动节点。远程接入时请先将节点服务通过 SSH 隧道转发到本地，再启动节点。'
  }
}
function onboarding() {
  const connected=routes().length>0
  const {mac}=joinGuide(db.join)
  const headline=connected?'从第一条消息开始':'接入你的第一台电脑'
  const info=connected ?
    '发给'+botName('he')+'一个问题，或选个项目，让项目里的伙伴接手。发送前可以换电脑和通道。':
    mac?'在新 Mac 上运行安装命令，再用一次性配对码接入。':'工作在接入的电脑上运行。先生成配对码，再到那台电脑完成连接。'
  return `<div class="intro"><div class="art" aria-hidden="true">${avatar('he')}<i></i>${stamp('Server')}<i></i>${stamp('Laptop')}</div><h2>${headline}</h2><p>${esc(info)}</p><div class="actions">${connected?btn('chat:he','找'+esc(botName('he'))+icon('ArrowUpRight',16),'primary'):btn(mac?'pair':'pairNow',icon('Link2',16)+(mac?'接入新 Mac':'生成配对码'),'primary')}${btn('addProject',icon('FolderPlus',16)+'新建项目','outline')}</div></div>`
}
function home() {
  const all=ordered(db.runs), groups=[['active','进行中',active,'LoaderCircle'],['attention','需处理',attention,'AlertCircle'],['done','已完成',r=>r.status==='succeeded','CircleCheck']]
  const counts=groups.map(([id,label,match,glyph])=>btn('filter:'+(filter===id?'':id),icon(glyph,15)+label+'<b>'+all.filter(match).length+'</b>','metric'+(filter===id?' active':''))).join('')
  let out=heading('工作概览',all.length?'最近的工作会自动更新。':'')+`<div class="workload">${counts}</div>`
  if (!all.length) return out+onboarding()+section('开始使用',row('bots',stamp('UsersRound'),'认识你的伙伴',db.bots.map(b=>b.name).join(' · '))+row('nodes',stamp('Monitor'),'设备与订阅',nodeCount()+' 台在线')+row('memory',stamp('BookOpen'),'管理记忆','给伙伴留下常用偏好和项目约定'))
  if (!nodeCount()) out+=`<div class="notice between"><span>当前没有在线设备</span>${btn('nodes','查看设备'+icon('ArrowRight',15),'outline')}</div>`
  if (filter) {
    const chosen=groups.find(x=>x[0]===filter)
    const rows=all.filter(chosen?.[2]||(()=>true))
    return out+section((chosen?.[1]||'全部工作')+' · '+rows.length,rows.map(runRow).join('')||blank('ListChecks','这里暂时没有工作'),btn('filter:','返回概览','slim'))
  }
  const todo=all.filter(attention), working=all.filter(active), history=all.filter(r=>!active(r)&&!attention(r))
  if(todo.length) out+=section('需要你处理',todo.slice(0,3).map(runRow).join(''),todo.length>3?btn('filter:attention','查看全部','slim'):'')
  if(working.length) out+=section('正在进行',working.slice(0,6).map(runRow).join(''),working.length>6?btn('filter:active','查看全部','slim'):'')
  out+=section('最近结束',history.slice(0,7).map(runRow).join('')||blank('Clock3','工作完成后，结果会留在原对话里。'),btn('filter:all','全部工作'+icon('ArrowRight',14),'slim'))
  return out
}


function bots() {
  return heading('伙伴','同一位伙伴可以和你私聊，也可以加入多个项目。',btn('addBot',icon('Plus',15)+'添加伙伴','outline'))+
    db.bots.map(b=>row('bot:'+b.id,avatar(b.id),b.name,b.role)).join('')
}
function profile() {
  const b=person(view.id)
  const projects=db.projects.filter(p=>p.team.includes(b.id))
  return heading(b.name,'',btn('editBot:'+b.id,icon('Pencil',15)+'编辑','outline'),avatar(b.id,'big'))+
    `<p class="words">${esc(b.role)}</p><div class="actions">${btn('chat:'+b.id,icon('MessageCircle')+'私聊','primary')+btn('remember','写记忆','outline')}</div>`+
    section('参与的项目',projects.map(p=>row('project:'+p.id,stamp(),p.name,p.team.map(botName).join(' · '))).join('')||blank('Folder','还没有加入项目',btn('addProject','新建项目','outline')))+
    section('负责的对话',threadRows(db.threads.filter(t=>t.bot_id===b.id))||blank('MessageCircle','还没有对话'))
}
function projectPage() {
  const p=project(view.id), chats=db.threads.filter(t=>t.project_id===p.id)
  return heading(p.name,p.team.length+' 位伙伴 · '+chats.length+' 个对话',btn('editProject:'+p.id,icon('Settings',15)+'管理团队','outline'),stamp('FolderOpen','big'))+
    `<div class="tags">${p.team.map(id=>btn('bot:'+id,avatar(id,'tiny')+trim(botName(id)),'outline slim')).join('')}</div>`+
    section('项目对话',threadRows(chats)||blank('MessagesSquare','从一个任务开始，交给项目里的伙伴。'),
      btn('new:'+p.id,icon('Plus',15)+'新对话','primary'))+
    section('项目记忆',memoryRows(db.memories.filter(m=>m.project_id===p.id)),btn('remember',icon('Bookmark',15)+'记一条','slim'))
}
function privatePage() {
  return heading('私聊','与伙伴单独聊，不带入项目记忆。',btn('new:',icon('Plus',15)+'新对话','primary'))+
    (threadRows(db.threads.filter(t=>!t.project_id))||blank('MessageCircle','还没有私聊'))
}

const scopes={global:'全局',project:'项目共享',bot:'伙伴通用',private:'仅私聊',project_bot:'项目内个人'}
const hasProject=s=>['project','project_bot'].includes(s)
const hasBot=s=>['bot','private','project_bot'].includes(s)
function memoryRows(items) {
  return ordered(items).map(m=>`<div class="detail"><div class="between"><div class="tags"><span class="badge">${scopes[m.scope]}</span>${m.project_id?trim(projectName(m.project_id)):''}${m.bot_id?trim(botName(m.bot_id)):''}</div>${ib('forget:'+m.id,'Trash2','忘记这条记忆')}</div>
    <p class="words memorytext">${esc(m.text)}</p><small>${when(m.created_at)}</small></div>`).join('')||blank('BookOpen','这里还没有记忆')
}
function memory() {
  return heading('记忆','每次最多带入范围内最新的 20 条。发送前可以关闭。',btn('remember',icon('Plus',15)+'记一条','primary'))+
    tabs([['','全部'],...Object.entries(scopes)])+
    memoryRows(db.memories.filter(m=>!filter||m.scope===filter))
}
function quotaPanel(n, now=Date.now()/1000) {
  const available=n.providers.filter(p=>p==='codex'||p==='agy')
  if(!available.length||n.revoked) return ''
  const snapshot=n.quota
  const pending=!!n.quota_pending
  const button=online(n)?btn('quota:'+n.id,icon(pending?'Clock3':'RefreshCw',14)+(pending?'查询中':'查询额度'),'outline slim','',pending?'disabled':''):''
  if(!snapshot&&!button) return ''
  const rows=snapshot?available.map(p=>{
    const prefix=esc(channel(p))
    const data=snapshot.providers?.[p]
    if(!Array.isArray(data)||!data.length) return `<p>${prefix} · 暂无数据</p>`
    return data.map(x=>{
      const expired=!Number.isFinite(snapshot.at)||now>=snapshot.at+300||(x.reset!=null&&now>=x.reset)
      const valid=Number.isFinite(x.remaining)&&x.remaining>=0&&x.remaining<=100
      const amount=expired?'已过期':valid?'剩余 '+x.remaining+'%':'暂无数据'
      const suffix=!expired&&x.reset?' · '+when(x.reset)+' 重置':''
      return `<p>${prefix} · ${esc(x.label)}　<b>${esc(amount)}</b>${suffix}</p>`
    }).join('')
  }).join(''):''
  return `<div class="pad"><div class="between"><small>${snapshot?'查询于 '+when(snapshot.at):pending?'等待设备回复':'暂无有效额度数据'}</small>${button}</div><div class="fine muted">${rows}</div></div>`
}
let quotaTimer
function expireQuotas() {
  clearTimeout(quotaTimer)
  if(view.page!=='nodes') return
  const now=Date.now()/1000
  let deadline=Infinity
  for(const n of db.nodes) {
    const el=document.getElementById('quota-'+n.id)
    if(!el||!n.quota) continue
    const html=quotaPanel(n,now)
    if(el.innerHTML!==html) el.innerHTML=html
    const expiry=n.quota.at+300
    if(expiry<=now) continue
    deadline=Math.min(deadline,expiry)
    for(const windows of Object.values(n.quota.providers||{})) {
      for(const w of windows||[]) if(w.reset>now) deadline=Math.min(deadline,w.reset)
    }
  }
  if(isFinite(deadline)) quotaTimer=setTimeout(expireQuotas,Math.ceil((deadline-now)*1000))
}
function nodeService(n) {
  if(n.revoked) return ''
  const managed=n.managed==null?'后台状态未知':n.managed?'登录后常驻':'未启用登录常驻'
  const upgrades=n.auto_update==null?'自动更新状态未知':n.auto_update?'自动更新已开启':'自动更新已关闭'
  return `<small>${managed} · ${upgrades}</small>`
}
function nodes() {
  const u=db.update
  const guide=joinGuide(db.join)
  let release=''
  if(u?.available) {
    release=`<div class="notice">${CURRENT_VERSION===u.version?'已更新至':'可更新至'} ${esc(u.version)} `
    if(/^https:\/\/[^/]/i.test(u.url)) release+=`<a href="${esc(u.url)}" target="_blank" rel="noopener noreferrer">查看发布说明 ↗</a>`
    release+='</div>'
  }
  const items=db.nodes.map(n=>`<div class="detail">
    <div class="row">${stamp('Monitor')}<b class="slot break">${esc(nodeTitle(n))}</b><span class="inline small">${dot(online(n))}${n.revoked?'已撤销':n.online?'在线':'离线'}</span></div>
    <div class="tags">${n.providers.map(p=>`<span class="badge">${esc(channel(p))}</span>`).join('')}</div>
    ${nodeService(n)}
    <div id="quota-${esc(n.id)}">${quotaPanel(n)}</div>
    <div class="between"><small>版本 ${esc(n.version||'未知')} · 上次连接 ${when(n.last_seen)||'未知'}</small>${n.revoked?'':btn('revoke:'+n.id,'撤销接入','slim danger')}</div></div>`).join('')
  return heading('设备与订阅',nodeCount()+' 台在线',btn('pair',icon('Link2',16)+'接入设备','primary'))+
    `<div class="notice between"><div class="slot"><b>${guide.title}</b><p class="explain">${guide.intro}</p></div>${btn('pairNow',icon('Link2',14)+'生成配对码','outline slim')}</div>`+
    (items||blank('Laptop','接入一台电脑，才能把任务交给伙伴。'))+
    section('使用本机订阅',`<div class="stack compact explain">${db.routing?'<p>可在对话设置中为 Codex、Antigravity 或 Kimi Code 开启自动选机。优先考虑较短的队列，再参考已知额度。发送前会请你确认本次设备。</p>':''}<p>Codex 和 Antigravity 的额度需手动查询，结果最多保留 5 分钟。未返回的数据请在对应工具内核对。</p><p>离线整理仅用于检查消息、记忆和复核流程，不调用 AI。任务不会自动切换到付费 API。</p></div>`)+
    section('版本',release+`<div class="explain">客户端自动更新${u?.enabled?'已开启':'已关闭'} · Bros ${CURRENT_VERSION} · 服务器 ${esc(db.server_version||db.version||'未知')}</div>`,btn('sync',icon('RefreshCw',14)+'刷新','slim'))
}

function closeSheet() {
  clearPairing()
  if(sheet.open) sheet.close()
  sheet.innerHTML=''
  dialogTask=null; traceId=''
}
function dialog(title,body,onSubmit=null,label='保存',red=false) {
  clearPairing()
  dialogTask=onSubmit; traceId=''
  sheet.innerHTML=`<div class="between modalHead"><h2 id="sheet-title">${esc(title)}</h2>${ib('close','X','关闭')}</div>
    <form class="dialogbody stack" autocomplete="off">${body}<div class="error" role="alert"></div>
    ${onSubmit?`<div class="modalEnd">${btn('close','取消','outline')}<button class="primary ${red?'red':''}" type="submit">${esc(label)}</button></div>`:''}</form>`
  if(!sheet.open) sheet.showModal()
  sheet.scrollTop=0
  sheet.querySelector('[autofocus]')?.focus()
}
const field=(title,html)=>`<label class="field">${esc(title)}${html}</label>`
const option=(value,title,selected)=>`<option value="${esc(value)}" ${selected===value?'selected':''}>${esc(title)}</option>`
const botOptions=(ids,selected)=>ids.map(id=>option(id,botName(id),selected)).join('')
const pick=(name,opts,mandatory=true)=>`<select name="${name}" ${mandatory?'required':''}>${opts}</select>`
const projectOptions=(selected,privateOK)=> (privateOK?option('','私聊',selected):'')+db.projects.map(p=>option(p.id,p.name,selected)).join('')
const nameField=(label,name)=>field(label,`<input name="name" required maxlength="80" autofocus value="${esc(name)}">`)
function editBot(id) {
  const b=person(id)
  dialog(b?'编辑伙伴':'添加伙伴',nameField('名字',b?.name)+
    field('职责与偏好',`<textarea name="role" required rows="5" maxlength="1200" placeholder="擅长什么，如何配合你工作">${esc(b?.role)}</textarea>`),async f=>{
      const result=await api('bots'+(id?'/'+id:''),{name:f.get('name').trim(),role:f.get('role').trim()})
      closeSheet()
      if(await sync(true)) go('bot',id||result.id)
    })
}
function editProject(id) {
  const p=project(id), team=p?.team || [view.page==='bot'?view.id:'he']
  dialog(p?'管理团队':'新建项目',nameField('项目名称',p?.name)+
    `<div class="stack compact"><span class="explain">项目伙伴 · 至少选一位</span><div class="team">${db.bots.map(b=>`<label class="check"><input type="checkbox" name="team" value="${esc(b.id)}" ${team.includes(b.id)?'checked':''}>${avatar(b.id,'tiny')+trim(b.name)}</label>`).join('')}</div></div>`,
    async f=>{
      if(!f.getAll('team').length) fail('请至少选一位伙伴')
      const result=await api('projects'+(p?'/'+id:''),{name:f.get('name').trim(),team:f.getAll('team')})
      closeSheet()
      if(await sync(true)) go('project',id||result.id)
    },p?'保存':'创建项目')
}


function remember(id) {
  const msg=detail?.messages.find(m=>String(m.id)===id)
  const pid=context(), bid=view.page==='bot'?view.id:msg?.bot_id || (inChat()?draft().bot_id:'he')
  const scope=(view.page==='memory'&&filter) || (pid?(msg?'project_bot':'project'):inChat()?'private':view.page==='bot'?'bot':'global')
  const text=msg?.text||''
  dialog('记一条',field('记住什么',`<textarea name="text" rows="4" autofocus required maxlength="1200" placeholder="写下之后还用得上的偏好、约定或决定">${esc(text.slice(0,1200))}</textarea>`)+
    (text.length>1200?'<p class="callout">原文较长，仅带入前 1200 个字符。请先精简。</p>':'')+
    field('使用范围',pick('scope',Object.entries(scopes).map(([s,t])=>option(s,t,scope)).join('')))+
    field('项目',pick('project_id',projectOptions(pid,false)))+field('伙伴',pick('bot_id',''))+
    '<div id="scopeInfo" class="note"></div>',async f=>{
      const s=f.get('scope')
      if(hasProject(s)&&!f.get('project_id')) fail('请先建一个项目，或选择其他范围。')
      await api('memories',{scope:s,project_id:hasProject(s)?f.get('project_id'):null,
        bot_id:hasBot(s)?f.get('bot_id'):null,text:f.get('text').trim()})
      closeSheet(); toast('已记住')
      if(view.page==='memory'&&filter) filter=s
      await sync(true)
    },'记住')
  const s=$('[name=scope]'), p=$('[name=project_id]'), b=$('[name=bot_id]')
  function update() {
    p.disabled=p.parentElement.hidden=!hasProject(s.value)
    b.disabled=b.parentElement.hidden=!hasBot(s.value)
    b.innerHTML=botOptions(allowed(hasProject(s.value)?p.value:null),b.value||bid)
    const info={global:'所有伙伴在项目和私聊中都能使用。',project:'这个项目的所有伙伴都能使用。',bot:'这位伙伴在项目和私聊中都能使用。',private:'仅限与这位伙伴的无项目私聊。',project_bot:'仅限这个项目里的这位伙伴。'}
    $('#scopeInfo').textContent=hasProject(s.value)&&!p.value?'还没有项目，请先新建项目。':info[s.value]
  }
  s.onchange=p.onchange=update; update()
}
function confirmAction(title,desc,label,path) {
  dialog(title,`<p class="words">${esc(desc)}</p>`,async()=>{
    await api(path,{})
    closeSheet(); await sync(true)
  },label,true)
}
const legacyCommand='python3 -m worker --server http://127.0.0.1:48742 --state ~/.bros/worker --name 我的电脑 --providers local,codex --pair-stdin'
let pairing=null, pairTimer=null
function clearPairing() {
  if(pairTimer!==null) clearInterval(pairTimer)
  pairing=null;pairTimer=null
}
function pairingIntro(join) {
  const {mac,help}=joinGuide(join)
  const cmd=join?join.command:legacyCommand
  const heading=mac?'在新 Mac 上运行安装命令':'在本机或通过 SSH 连接'
  return `<div class="stack compact"><div class="between"><b>1. ${heading}</b>${cmd?btn('copycmd',icon('Copy',14)+'复制命令','outline slim'):''}</div>
    <p class="explain">${help}</p>
    ${cmd?`<pre id="command">${esc(cmd)}</pre>`:mac?'<p class="callout">暂时没有可用的安装命令。请检查局域网连接。</p>':''}
    ${!join?'<small>按实际安装的工具调整名称和通道。仅检查连接时可只保留 local。</small>':''}
    ${mac&&join.address?`<small>连接到 ${esc(join.address)}</small>`:''}</div>`
}
function pairAction(expired=false) {
  return `<div class="between"><small>${expired?'配对码已过期':'一次有效，5 分钟后过期'}</small>${btn('generateCode',expired?'重新生成':'生成配对码','primary')}</div>`
}
function pair(withCode=false) {
  dialog('接入设备',pairingIntro(db.join)+`<div class="stack compact">
    <b>2. 等终端提示后再粘贴配对码</b>
    <p class="explain">请只在受信任的电脑上使用。不要把配对码写进命令或发给其他人。</p>
    <div id="pairStep">${pairAction()}</div></div>`)
  if(withCode||!db.join) return generateCode()
}
async function generateCode() {
  const result=await api('nodes/pair',{})
  clearPairing()
  pairing={id:result.pairing_id,expires:result.expires_at}
  $('#pairStep').innerHTML=`<div class="stack compact">
    <pre class="code" id="pairCode">${esc(result.code)}</pre>
    <div class="between"><small id="remaining"></small>${btn('copycode',icon('Copy',14)+'复制配对码','primary')}</div>
    <small>${pairing.id?'等待设备接入…':'完成后请到设备列表核对状态。'}</small>
    ${pairing.id?'':btn('nodes','查看设备','outline')}</div>`
  pairTimer=setInterval(refreshPairing,1000)
  refreshPairing()
  $('#pairStep')?.scrollIntoView?.({block:'nearest'})
}
function refreshPairing() {
  if(!pairing||!sheet.open) return
  const n=pairing.id&&db.nodes.find(n=>n.pairing_id===pairing.id)
  if(n) {
    dialog('设备已接入',`<div class="stack compact"><div class="row">${stamp('Monitor')}<b class="slot">${esc(nodeTitle(n))}</b><span class="inline">${dot(online(n))}${n.revoked?'已撤销':online(n)?'在线':'离线'}</span></div>
      <div class="tags">${n.providers.map(p=>`<span class="badge">${esc(channel(p))}</span>`).join('')}</div>
      ${nodeService(n)}</div><div class="modalEnd">${btn('nodes','查看设备','primary')}</div>`)
    return
  }
  const left=Math.ceil(pairing.expires-Date.now()/1000)
  if(!(left>0)) {
    clearPairing()
    $('#pairStep').innerHTML=pairAction(true)
    return
  }
  $('#remaining').textContent=`剩余 ${Math.floor(left/60)}:${String(left%60).padStart(2,'0')}`
}
function create() {
  dialog('新建',`<div class="items">${row('new:',stamp('Lock'),'私聊','从项目外开始')+
    db.projects.map(p=>row('new:'+p.id,stamp(),p.name,'新建项目对话')).join('')+
    row('addProject',stamp('FolderPlus'),'新建项目')+row('addBot',stamp('UserPlus'),'添加伙伴')+
    row('remember',stamp('Bookmark'),'记一条')+row('pair',stamp('Link2'),'接入设备')}</div>`)
}
function search() {
  dialog('搜索对话','<input type="search" id="query" aria-label="搜索对话" autofocus placeholder="搜索标题、项目或伙伴"><div class="results" id="matches"></div>')
  const input=$('#query')
  input.oninput=()=>{
    const q=input.value.trim().toLowerCase()
    $('#matches').innerHTML=threadRows(db.threads.filter(t=>[t.title,projectName(t.project_id),botName(t.bot_id)].some(v=>v.toLowerCase().includes(q))))||blank('Search','没有匹配的对话')
  }
  input.oninput()
}
function treeOptions() {
  const groups=[['','所有对话'],['run','进行中'],...db.bots.map(b=>[b.id,b.name])]
  dialog('筛选对话','<div class="items">'+groups.map(([key,text])=>row('tree:'+key,person(key)?avatar(key):icon(key?'LoaderCircle':'ListChecks'),text,'',treeFilter===key?icon('Check'):'')).join('')+'</div>')
}
function routeOptions(d) {
  const fixed=routes(), auto=automaticRoutes()
  const group=(title,items)=>items.length?
    `<optgroup label="${title}">${items.map(r=>option(r.id,r.label,d.route)).join('')}</optgroup>`:''
  return option('',fixed.length||auto.length?'请选择设备和通道':'暂时没有可用的设备',route(d)?.id||'')+
    group('指定设备',fixed)+group('自动选机 · 固定通道',auto)
}
function describeRoute(c) {
  if(!c) return '请在设备与订阅中核对连接。'
  if(c.node_id==='auto') return autoSummary(c)+'。问题和相关上下文可能发往任一支持 '+channel(c.provider)+' 的可信设备。使用设备默认模型，每次发送前确认，不跨通道。'
  if(c.provider==='local') return '离线整理只检查链路，会回显内容，不调用 AI。'
  if(c.provider==='api') return '付费 API 每次发送前需要确认。'
  return '使用所选电脑的本机 CLI，可能消耗订阅额度。'
}
function settings() {
  const d=draft(), people=allowed(context())
  dialog('对话设置',
    (current()?'':field('对话标题 · 可选',`<input name="title" maxlength="160" placeholder="默认取第一条消息的前 32 个字" value="${esc(d.title)}">`))+
    field('负责人',pick('bot_id',botOptions(people,d.bot_id)))+
    field('设备与通道',pick('route',routeOptions(d)))+
    '<p id="routeInfo" class="explain"></p>'+
    field('模型名称 · 可选',`<input name="model" maxlength="100" placeholder="沿用设备默认模型" value="${esc(d.model)}">`)+
    field('单次复核',pick('reviewer_id','',false))+
    '<p class="explain">复核者会在同一设备和通道收到本次问题和答复，不另附历史对话，答复中可能引用历史内容。</p>'+
    `<label class="check"><input type="checkbox" name="memory" ${d.use_memory?'checked':''}>使用各自范围内的长期记忆</label>
    <p class="explain">负责人还可参考自己在这里最近的 5 轮成功对话。</p>`,f=>{
      const selected=route({route:f.get('route')||''})
      if(!selected) fail('所选设备或通道已不可用，请重新选择。')
      const name=selected.node_id==='auto'?'':(f.get('model')||'').trim()
      if(!/^[A-Za-z0-9_.:/-]{0,100}$/.test(name)) fail('请输入有效的模型名称，例如工具中显示的模型 ID。')
      if(f.has('title')) d.title=f.get('title').trim()
      d.bot_id=f.get('bot_id');d.route=f.get('route');d.model=name
      d.reviewer_id=f.get('reviewer_id')||'';d.use_memory=f.has('memory')
      closeSheet();render()
    })
  const b=$('[name=bot_id]'), rev=$('[name=reviewer_id]'), r=$('[name=route]'), model=$('[name=model]')
  function reviewers(id) { rev.innerHTML=option('','本次不复核','')+botOptions(people.filter(x=>x!==b.value),id) }
  function help() {
    const c=route({route:r.value})
    model.parentElement.hidden=model.disabled=!c||c.provider==='local'||c.node_id==='auto'
    $('#routeInfo').textContent=describeRoute(c)
  }
  reviewers(d.reviewer_id);help()
  b.onchange=()=>reviewers(rev.value)
  r.onchange=()=>{model.value='';help()}
}


const inChat=()=>view.page==='new'||view.page==='thread'
const tasks=()=>current()?matching(view.id):[]
const eventsFor=id=>detail?.events.filter(e=>e.run_id===id)||[]
const summary=r=>[botName(r.bot_id),nodeTitle(node(r.node_id)),channel(r.provider),r.model].filter(Boolean).join(' · ')
function message(m) {
  const mine=m.role==='user',r=by(db.runs,m.run_id)
  const side=r?.kind==='review'?' · 复核':''
  return `<article class="message ${mine?'mine':''}">${mine?'':avatar(m.bot_id)}<div class="slot">
    <div class="meta">${mine?'':`<b class="trim">${esc(botName(m.bot_id)+side)}</b>`}<small>${when(m.created_at)}</small>
    ${btn('remember:'+m.id,icon('Bookmark',14)+'记住','plain','记住这条消息')}</div>
    <div class="words" dir="auto">${esc(m.text)}</div></div></article>`
}
function traceBody(id) {
  const r=by(db.runs,id)
  const others=tasks().filter(x=>x.id!==id)
  return `<div class="stack"><div class="between">${trim(summary(r))}${runStatus(r.status)}</div>
    <p class="explain">${r.kind==='review'?'单次复核':r.reviewer_id?'回答后请'+esc(botName(r.reviewer_id))+'复核':'独立回答'} · ${r.use_memory?'已开启记忆':'未使用记忆'}</p>
    <div class="steps">${eventsFor(id).map(e=>`<div class="step"><small>${when(e.created_at)}</small><p>${esc(e.note)}</p></div>`).join('')||'正在读取记录…'}</div>
    ${r.error?`<p class="callout">${esc(r.error)}</p>`:''}
    ${others.length?section('其他任务',others.map(o=>row('trace:'+o.id,avatar(o.bot_id),botName(o.bot_id)+(o.kind==='review'?' · 复核':' · 回答'),when(o.created_at),runStatus(o.status))).join('')):''}</div>`
}
const errorHelp={
  auth_required:'请在所选电脑上检查登录状态。',rate_limit:'当前通道已限流，请检查额度再试。',
  timeout:'等待结果超时，请先核对用量。',unsupported_model:'此通道不支持指定的模型。',
  model_not_allowed:'这台电脑不允许使用指定的模型。',provider_unavailable:'这台电脑暂时无法使用所选通道。',
  connection_lost:'设备连接中断。',sensitive_output:'已拦截可能包含敏感信息的答复。',
  output_too_large:'答复过长，建议缩小问题范围。',tool_blocked:'已拦截未经授权的工具调用。',
  cli_failed:'本机工具执行失败，请核对安装与登录状态。'
}
function runline(r) {
  const last=eventsFor(r.id).at(-1)
  const note=(last?.note||'')+(errorHelp[r.error]||'')
  return `<div class="runline" aria-live="polite"><div class="row">${runStatus(r.status)}<span class="slot muted trim small">${esc(summary(r))}</span>
    ${btn('trace:'+r.id,icon('Activity',14)+'轨迹','plain','查看运行轨迹')}
    ${active(r)&&r.status!=='cancelling'?btn('cancel:'+r.id,icon('CircleStop',14)+'停止','slim danger'):''}</div>
    ${note&&(r.status!=='succeeded'||last?.kind==='review_skipped')?`<p class="${attention(r)?'warn':'muted'}">${esc(note)}</p>`:''}</div>`
}
function chat() {
  const d=draft(), pid=context(), currentRun=current()&&latest(view.id)
  let out=`<div class="cross">${btn(pid?'project:'+pid:'private',icon(pid?'Folder':'Lock',14)+trim(projectName(pid)),'plain')}
    ${btn('remember',icon('Bookmark',14)+'记一条','plain')}</div>`
  if(detail?.messages.length) out+=detail.messages.map(message).join('')
  else if(current()&&loadingThread) out+='<p class="muted">正在读取对话…</p>'
  else if(current()&&!detail) out+=blank('WifiOff','暂时无法读取对话',btn('sync','重试','outline'))
  else out+=`<div class="chatstart">${avatar(d.bot_id,'big')}<h1>和${esc(botName(d.bot_id))}聊聊</h1>
     <p>${esc(person(d.bot_id)?.role)}</p><p>${pid?'对话留在当前项目。':'这次私聊不带入项目记忆。'}</p></div>`
  return out+(currentRun?runline(currentRun):'')
}
function composer() {
  const d=draft(), r=route(d), busyThread=tasks().some(active)
  const fallback=routes().length?'选择设备与通道':'接入设备'
  const prompt=busyThread?'可以先写草稿，任务结束后再发':'把问题或任务交给'+botName(d.bot_id)+'…'
  const hint=!r?'选择一台在线设备后再发。':r.node_id==='auto'?autoSummary(r):r.provider==='local'?'离线整理仅检查流程，不调用 AI。':r.provider==='api'?'付费 API，发送前将单独确认。':'将使用这台电脑的 CLI，可能消耗订阅额度。'
  return `<div class="wrap">${d.reviewer_id?`<div class="cross">${btn('dropReviewer',icon('ShieldCheck',14)+trim('本次请'+botName(d.reviewer_id)+'复核')+icon('X',13),'outline','取消单次复核')}</div>`:''}
    <div class="compose"><textarea id="write" rows="2" maxlength="12000" aria-label="消息" placeholder="${esc(prompt)}" ${busy?'readonly':''}></textarea>
    <div class="composetools">
    ${btn('settings',avatar(d.bot_id,'tiny')+trim(botName(d.bot_id))+icon('ChevronDown',12),'slim','选择负责人')}
    ${btn(routes().length?'settings':'nodes',icon('Monitor',15)+trim(r?.label||fallback),'slim route',r?.label||fallback)}
    ${btn('settings',icon('SlidersHorizontal',16),'icon','对话设置与单次复核')}
    ${btn('send',icon('ArrowUp',18),'primary send',busyThread?'等待当前任务结束':'发送',busy||busyThread||!d.text.trim()?'disabled':'')}
    </div></div>
    <div class="hint"><span class="slot trim" title="${esc(hint)}">${esc(hint)}</span>${btn('memoryToggle',icon(d.use_memory?'BookOpen':'EyeOff',14)+(d.use_memory?'记忆已开':'记忆已关'),'plain','切换长期记忆',`aria-pressed="${d.use_memory}"`)}</div></div>`
}
function payload(d,r) {
  const auto=r.node_id==='auto'
  if(auto&&(!autoProviders.includes(r.provider)||!r.preview)) fail('请先确认可用设备。')
  const body={bot_id:d.bot_id,node_id:r.node_id,provider:r.provider,model:auto?'':d.model,text:d.text.trim(),
    use_memory:d.use_memory,reviewer_id:d.reviewer_id||null}
  if(r.provider==='api') body.allow_paid=true
  // A recommendation can change between attempts, even after a successful send
  // whose response was lost. Retain the original request ID for the same work.
  const signature=JSON.stringify(body)
  if(d.signature!==signature) {d.request=crypto.randomUUID();d.signature=signature}
  if(auto) body.preview_node_id=r.preview.id
  return {...body,request_id:d.request}
}
async function startSend() {
  const d=draft(),r=route(d)
  if(!d.text.trim()||tasks().some(active)) return
  if(!r) return routes().length?settings():go('nodes')
  const team=allowed(context())
  if(!team.includes(d.bot_id)||d.reviewer_id&&!team.includes(d.reviewer_id)) {
    settings();fail('团队已变动，请重新确认负责人和复核伙伴。')
  }
  const paid=r.provider==='api', auto=r.node_id==='auto'
  if(auto&&!r.preview) fail(autoSummary(r))
  if(!auto&&!paid&&!d.reviewer_id) return send(d,r)
  const destination=auto?`<div class="stack compact">
    <h3>本次发往 ${esc(nodeTitle(r.preview))}</h3>
    ${r.reason?`<small>${esc(r.reason)}</small>`:''}
    <p>这台设备会收到问题、负责人相关的近期对话${d.use_memory?'和适用的记忆':''}。只使用 ${esc(channel(r.provider))} 默认模型，可能消耗订阅额度。设备变化时会请你重新确认。</p></div>`:''
  const review=d.reviewer_id?`<p>${esc(botName(d.reviewer_id))}将在同一通道复核一次，只收到本次问题与答复${d.use_memory?'，以及自己可用的记忆':''}。不会直接收到过往对话，答复本身可能引用历史内容。</p>`:''
  const fee=paid?`<label class="check callout"><input name="allow_paid" type="checkbox" required>允许本次使用付费 API${d.reviewer_id?'，包括一次回答和一次复核':''}。费用按服务商实际用量计算。</label>`:''
  dialog(auto?'确认执行设备':paid?'确认付费调用':'授权单次复核',`<div class="note">${esc(botName(d.bot_id)+' · '+r.label)}</div>${destination}${review}${fee}`,
    async f=>{
      if(paid&&!f.has('allow_paid')) fail('请确认付费调用')
      if(auto&&route(d)?.preview?.id!==r.preview.id) {
        closeSheet()
        fail('推荐设备已变化，草稿已保留。请再次发送并核对设备。')
      }
      closeSheet();await send(d,r)
    },d.reviewer_id&&!paid?'授权并发送':'确认并发送')
}
async function send(d,r) {
  const body=payload(d,r)
  let receipt
  $('#write').readOnly=true
  try {
    if(!current()) {
      const title=d.title||[...body.text.replace(/\s+/g,' ')].slice(0,32).join('')
      const project_id=context(), bot_id=d.bot_id
      const {id}=await api('threads',{title,project_id,bot_id})
      drafts.delete(draftId());delete d.title
      db.threads.unshift({id,title,project_id,bot_id,updated_at:Date.now()/1000})
      view={page:'thread',id}
      drafts.set(draftId(),d); branches.set(project_id||'',true)
    }
    receipt=await api('threads/'+view.id+'/send',body)
    d.text='';d.reviewer_id='';delete d.signature;delete d.request
    moved=true
  } finally {
    await sync(true)
  }
  if(r.node_id==='auto') {
    const actual=node(receipt.node_id||by(db.runs,receipt.id)?.node_id)
    if(actual) toast('已交给 '+nodeTitle(actual)+' · '+channel(r.provider))
  }
}


const pages={home,bots,bot:profile,project:projectPage,private:privatePage,memory,nodes,new:chat,thread:chat}
function go(page,id='',bot_id='') {
  closeSheet()
  shell.classList.remove('open')
  view=page==='new'?{page,project_id:id||null,bot_id:bot_id||allowed(id)[0]}:{page,id}
  if(page==='new'||page==='thread'||page==='project') branches.set(context()||'',true)
  detail=null; filter=''; moved=true; loadingThread=page==='thread';threadQuery++
  render()
  if(loadingThread) loadThread()
  if(page==='new') $('#write')?.focus()
}
function render() {
  if(!db) return
  if(composing) {postponed=true;return}
  const old=$('#write'), focused=old&&document.activeElement===old
  const y=scrollArea.scrollTop, bottom=(scrollArea.scrollHeight-scrollArea.clientHeight-y)<72
  const dock=$('#dock')
  sidebar();header()
  $('#content').classList.toggle('dialogue',inChat())
  $('#content').innerHTML=pages[view.page]()
  expireQuotas()
  if(inChat()) {
    // Keep the same textarea while tasks update, including keyboard and selection.
    const html=composer()
    if(!moved&&old&&old.dataset.key===draftId()&&old.value===draft().text) {
      const temp=document.createElement('div')
      temp.innerHTML=html
      const next=temp.querySelector('#write')
      old.placeholder=next.placeholder;old.readOnly=next.readOnly
      dock.querySelector('.composetools').replaceWith(temp.querySelector('.composetools'))
      dock.querySelector('.hint').replaceWith(temp.querySelector('.hint'))
      dock.querySelector('.cross')?.remove()
      if(temp.querySelector('.cross')) dock.querySelector('.wrap').prepend(temp.querySelector('.cross'))
    } else {
      dock.innerHTML=html
      const el=$('#write')
      el.value=draft().text;el.dataset.key=draftId()
      if(focused) el.focus({preventScroll:true})
    }
    scrollArea.scrollTop=moved||bottom?scrollArea.scrollHeight:y
  } else {
    dock.innerHTML=''
    scrollArea.scrollTop=moved?0:y
  }
  moved=false
  if(traceId&&sheet.open) {
    const prev=$('#trace .steps')?.scrollTop||0
    $('#trace').innerHTML=traceBody(traceId)
    $('#trace .steps').scrollTop=prev
  }
}
async function loadThread() {
  const seq=++threadQuery, id=view.id
  try {
    const data=await api('threads/'+id)
    if(seq!==threadQuery) return
    detail=data
  } catch(e) {
    if(seq!==threadQuery) return
    connectionError=e.message
    banner()
  }
  loadingThread=false
  render()
}
function hasDraft() {return [...drafts.values()].some(d=>!!d.text||!!d.title)}
function reloadSafe() {
  return !hasDraft()&&!sheet.open&&!busy&&!composing&&!db.runs.some(active)&&!connectionError
}
function banner() {
  const box=$('#offline')
  let msg=''
  if(connectionError) msg=esc(connectionError)+' '+btn('sync','重新连接','outline slim')
  else if(db?.version&&db.version!==CURRENT_VERSION) {
    const url=new URL(location.href)
    const safe=reloadSafe()
    if(safe&&url.searchParams.get('client')!==db.version) {
      url.searchParams.set('client',db.version)
      location.replace(url.href)
      return
    }
    msg=`Bros ${esc(db.version)} 已就绪。${safe?btn('reload','刷新页面','outline slim'):'保留当前页面，待草稿和任务处理完再切换。'}`
  }
  box.hidden=!msg
  if(box.innerHTML!==msg) box.innerHTML=msg
}
async function sync(force=false) {
  const seq=++queryNumber
  try {
    const fresh=await api('state'+(!force&&db?'?since='+db.revision:''))
    if(seq!==queryNumber) return false
    const retry=!!connectionError
    connectionError=''
    const routeChanged=fresh.routing&&JSON.stringify(db?.routing)!==JSON.stringify(fresh.routing)
    const joinChanged=fresh.join&&JSON.stringify(db?.join)!==JSON.stringify(fresh.join)
    const updated=!fresh.unchanged||db?.version!==fresh.version||routeChanged||joinChanged
    if(fresh.unchanged) {
      db.version=fresh.version; db.update=fresh.update
      if(fresh.routing) db.routing=fresh.routing
      if(fresh.join) db.join=fresh.join
    } else db=fresh
    if(updated||retry) {
      refreshPairing()
      if(current()) await loadThread()
      else render()
    }
  } catch(e) {
    if(seq!==queryNumber) return false
    connectionError=e.message
    if(!db) $('#content').innerHTML=blank('WifiOff','正在等待 Bros 服务器…')
  } finally {
    if(seq===queryNumber) {lastSync=Date.now();banner()}
  }
  return !!db&&!connectionError
}
async function act(button) {
  const [a,id='']=button.dataset.act.split(':')
  if(a==='side') {
    shell.classList.toggle(matchMedia('(max-width:640px)').matches?'open':'fold');return
  }
  if(a==='close') return closeSheet()
  if(a==='sync') return sync(true)
  if(!db) return
  if(a==='reload'&&reloadSafe()) return location.reload()
  if(a==='chat') return go('new','',id)
  if(Object.hasOwn(pages,a)) return go(a,id)
  switch(a) {
    case 'branch': branches.set(id,button.getAttribute('aria-expanded')!=='true');return sidebar()
    case 'filter': filter=id;moved=true;return render()
    case 'tree': treeFilter=id;closeSheet();return sidebar()
    case 'treefilter': return treeOptions()
    case 'create': return create()
    case 'search': return search()
    case 'pair': return pair()
    case 'pairNow': return pair(true)
    case 'generateCode': return generateCode()
    case 'quota': {
      const n=node(id)
      if(!online(n)||n.quota_pending) return
      button.disabled=true
      try { await api('nodes/'+id+'/quota',{}); await sync(true) }
      finally {button.disabled=false}
      return
    }
    case 'copycode': case 'copycmd': {
      const isCode=a==='copycode'
      if(isCode) refreshPairing()
      const value=$(isCode?'#pairCode':'#command')?.textContent
      if(!value||isCode&&!pairing) return
      try {await navigator.clipboard.writeText(value);button.textContent='已复制'}
      catch {fail('无法直接复制，请手动选中'+(isCode?'配对码':'命令')+'复制。')}
      return
    }
    case 'addBot': case 'editBot': return editBot(id)
    case 'addProject': case 'editProject': return editProject(id)
    case 'remember': return remember(id)
    case 'forget': return confirmAction('忘记这条记忆？','之后不再单独引用这条记忆。已发送的消息与答复仍会保留，最近 5 轮可能继续带入。要隔离旧内容，请新建对话。','忘记','memories/'+id+'/forget')
    case 'revoke': return confirmAction('撤销'+nodeTitle(node(id))+'的接入？','该设备将无法领取新任务。排队中的工作会取消，运行中任务的结果可能无法确认。再次连接需要重新配对。','撤销接入','nodes/'+id+'/revoke')
    case 'settings': return settings()
    case 'dropReviewer':draft().reviewer_id='';return render()
    case 'memoryToggle':draft().use_memory=!draft().use_memory;return render()
    case 'send': return startSend()
    case 'cancel':
      await api('runs/'+id+'/cancel',{})
      toast('停止请求已提交');return sync(true)
    case 'run': {
      const selected=by(db.runs,id)
      go('thread',selected.thread_id)
      if(latest(selected.thread_id)?.id===id) return
      // An older run can have a different outcome from the latest turn.
      dialog('运行轨迹',`<div id="trace">${traceBody(id)}</div>`)
      traceId=id;return
    }
    case 'trace':
      dialog('运行轨迹',`<div id="trace">${traceBody(id)}</div>`)
      traceId=id;return
  }
}
async function guard(fn) {
  if(busy) return
  busy=true
  const submit=$('#sheet [type=submit]')
  if(submit) submit.disabled=true
  try {await fn()} catch(e) {warn(e.message)}
  finally {
    busy=false
    if(submit) submit.disabled=false
    if($('#write')) {
      $('#write').readOnly=false
      $('.send').disabled=!draft().text.trim()||tasks().some(active)
    }
  }
}
// Browser startup
document.addEventListener('click',event=>{
  const button=event.target.closest('[data-act]')
  if(button) guard(()=>act(button))
})
document.addEventListener('keydown',event=>{
  if(event.isComposing||composing||event.keyCode===229) return
  if(event.key==='Escape'&&!sheet.open) shell.classList.remove('open')
  if(event.key==='Enter'&&!event.shiftKey&&event.target.id==='write') {
    event.preventDefault()
    if(!event.repeat) guard(startSend)
  }
  if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'&&!sheet.open&&db) {
    event.preventDefault();guard(search)
  }
})
document.addEventListener('input',event=>{
  if(event.target.id==='write') {
    draft().text=event.target.value
    $('.send').disabled=!draft().text.trim()||busy||tasks().some(active)
  }
})
document.addEventListener('compositionstart',()=>{composing=true})
document.addEventListener('compositionend',()=>{
  composing=false
  if(postponed) {postponed=false;queueMicrotask(render)}
})
sheet.addEventListener('submit',e=>{
  e.preventDefault()
  if(dialogTask) guard(()=>dialogTask(new FormData(e.target)))
})
sheet.addEventListener('cancel',e=>{e.preventDefault();if(!busy)closeSheet()})
window.addEventListener('beforeunload',e=>{
  if(hasDraft()) { e.preventDefault(); e.returnValue=true }
})
document.addEventListener('visibilitychange',()=>{
  if(!document.hidden) refreshPairing()
  if(!document.hidden) expireQuotas()
  if(!document.hidden&&Date.now()-lastSync>1500&&!busy) sync()
})
async function poll() {
  if(!busy) await sync()
  setTimeout(poll,3000)
}
poll()
