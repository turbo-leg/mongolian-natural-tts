"""One-click verdict page, served on localhost only (127.0.0.1).

The caller supplies groups of takes; each click appends a `verdict` event to the log.
Nothing here installs a take or edits a script: a misclick only appends a log line,
and a later click on the same take supersedes it.

    serve('Voice review', groups, static_root, log)
    groups = [{'title': str, 'note': str, 'items': [
        {'take_id', 'label', 'text' (voice text), 'caption', 'audio' (path under static_root), 'meta': {...}}]}]
"""
import http.server
import json
import mimetypes
import pathlib
import re
import urllib.parse

REASONS = ['mispronounced', 'robotic', 'wrong stress', 'pacing', 'accent drift', 'glitch', 'wording']

PAGE = r'''<!doctype html><html><head><meta charset="utf-8"><title>__TITLE__</title><style>
body{margin:0;background:#F7F6F2;color:#1A2433;font-family:Inter,system-ui,Arial,sans-serif}
main{max-width:1040px;margin:auto;padding:36px 24px 80px}
h1{font:36px Georgia,serif;margin:0 0 6px}h2{font-size:18px;margin:34px 0 4px}p{color:#52647A;margin:4px 0 14px;max-width:760px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
article{border-top:3px solid #1A2433;background:#FBFAF6;padding:12px 14px 14px;border-radius:0 0 10px 10px}
article.good{border-top-color:#2E8B57}article.off{border-top-color:#D9534F}
h3{font-size:14px;margin:0 0 8px;display:flex;justify-content:space-between}
.words{font-size:16px;line-height:1.9;margin:0 0 10px}
.words span{cursor:pointer;padding:1px 3px;border-radius:4px}.words span:hover{background:#FFD24A66}
.words span.bad{background:#D9534F;color:#fff}
.voice{font-size:12px;color:#6B7A8C;margin:0 0 10px;word-break:break-word}
audio{width:100%;height:36px;margin-bottom:10px}
button{font:600 13px Inter,system-ui,Arial,sans-serif;border:2px solid #1A2433;background:none;color:#1A2433;border-radius:8px;padding:6px 12px;cursor:pointer;margin:0 6px 6px 0}
button.on{background:#1A2433;color:#F7F6F2}button.good.on{background:#2E8B57;border-color:#2E8B57}button.off.on{background:#D9534F;border-color:#D9534F}
.reasons button{font-weight:500;font-size:12px;padding:4px 9px;border-width:1px}
input{width:100%;box-sizing:border-box;border:1px solid #B9C2CC;border-radius:8px;padding:7px 9px;font:13px Inter,system-ui,Arial,sans-serif;background:#fff;color:#1A2433}
.saved{font-size:12px;color:#2E8B57;height:16px;margin-top:6px}
</style></head><body><main>
<h1>__TITLE__</h1>
<p>Listen, then mark each take <b>Good</b> or <b>Off</b>. For an off take, pick a reason and click every word that went wrong (click again to unmark). Every click is saved straight away; clicking again updates it. <b>Prefer</b> marks your pick without modifying any scripts.</p>
<div id="root"></div></main>
<script>
const REASONS = __REASONS__;
let state = {};
const esc = s => s.replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const spoken = t => t.replace(/\[[^\]]*\]/g, ' ').trim().split(/\s+/).filter(Boolean);
async function load() {
  const [groups, saved] = await Promise.all([fetch('/api/groups').then(r => r.json()), fetch('/api/state').then(r => r.json())]);
  state = saved;
  document.getElementById('root').innerHTML = groups.map(g => `<h2>${esc(g.title)}</h2><p>${esc(g.note || '')}</p><div class="grid">` +
    g.items.map(it => card(it)).join('') + '</div>').join('');
  window.ITEMS = Object.fromEntries(groups.flatMap(g => g.items).map(it => [it.take_id, it]));
  document.querySelectorAll('audio').forEach(a => a.onplay = () => document.querySelectorAll('audio').forEach(o => { if (o !== a) o.pause(); }));
}
function card(it) {
  const s = state[it.take_id] || {};
  const bad = s.word_indexes || [];
  const words = spoken(it.text).map((w, i) => `<span class="${bad.includes(i) ? 'bad' : ''}" onclick="toggleWord('${it.take_id}',${i})">${esc(w)}</span>`).join(' ');
  const reasons = REASONS.map(r => `<button class="${s.reason === r ? 'on' : ''}" onclick="setv('${it.take_id}',{verdict:'off',reason:'${r}'})">${r}</button>`).join('');
  return `<article id="c-${it.take_id}" class="${s.verdict || ''}"><h3><span>${esc(it.label)}</span></h3>
  <div class="words">${words}</div><div class="voice">${esc(it.caption && it.caption !== spoken(it.text).join(' ') ? 'caption: ' + it.caption : '')}</div>
  <audio controls preload="none" src="/files/${encodeURI(it.audio)}"></audio>
  <div><button class="good ${s.verdict === 'good' ? 'on' : ''}" onclick="setv('${it.take_id}',{verdict:'good',reason:null,word_indexes:[]})">Good</button>
  <button class="off ${s.verdict === 'off' ? 'on' : ''}" onclick="setv('${it.take_id}',{verdict:'off'})">Off</button>
  <button class="${s.prefer ? 'on' : ''}" onclick="setv('${it.take_id}',{prefer:${!s.prefer}})">Prefer</button></div>
  <div class="reasons">${reasons}</div>
  <input placeholder="note (optional), press Enter" value="${esc(s.note || '')}" onkeydown="if(event.key==='Enter')setv('${it.take_id}',{note:this.value})">
  <div class="saved">${s.ts ? 'saved ' + s.ts.slice(11, 16) : ''}</div></article>`;
}
function toggleWord(id, i) {
  const cur = (state[id] || {}).word_indexes || [];
  setv(id, {verdict: 'off', word_indexes: cur.includes(i) ? cur.filter(x => x !== i) : [...cur, i].sort((a, b) => a - b)});
}
async function setv(id, patch) {
  const it = window.ITEMS[id];
  const cur = Object.assign({}, state[id] || {}, patch);
  if (!cur.verdict) cur.verdict = 'good';
  const words = spoken(it.text);
  const body = {take_id: id, verdict: cur.verdict, reason: cur.reason || null, note: cur.note || '', prefer: !!cur.prefer,
    word_indexes: cur.word_indexes || [], words: (cur.word_indexes || []).map(i => words[i]), meta: it.meta || {}};
  const saved = await fetch('/api/verdict', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}).then(r => r.json());
  state[id] = saved;
  const el = document.getElementById('c-' + id);
  const audio = el.querySelector('audio'), t = audio.currentTime, playing = !audio.paused;
  el.outerHTML = card(it);
  const a2 = document.getElementById('c-' + id).querySelector('audio');
  a2.onplay = () => document.querySelectorAll('audio').forEach(o => { if (o !== a2) o.pause(); });
  if (playing) { a2.currentTime = t; a2.play(); }
}
load();
</script></body></html>'''


def word_indexes(ev):
    """Indexes of every word marked wrong in a verdict (old events only have `word`)."""
    ws = ev.get('words') or ([ev['word']] if ev.get('word') else [])
    return [w['index'] for w in ws if w.get('index') is not None]


def record(log, body, word_map=None):
    """Turn one click into a verdict event. Kept separate from the server so it can be tested."""
    if body.get('word_indexes') is not None:
        pairs = list(zip(body['word_indexes'], body.get('words') or []))
    elif body.get('word_index') is not None:
        pairs = [(body['word_index'], body.get('word'))]
    else:
        pairs = []
    words = []
    for idx, spoken in pairs:
        w = {'index': idx, 'spoken': re.sub(r'^[^\w]+|[^\w]+$', '', spoken or '')}
        if word_map and idx < len(word_map):
            w['written'] = word_map[idx]
        words.append(w)
    meta = body.get('meta') or {}
    return log.append('verdict', take_id=body['take_id'], verdict=body['verdict'], reason=body.get('reason'),
                      word=words[0] if words else None, words=words,
                      note=body.get('note') or '', prefer=bool(body.get('prefer')), source='click',
                      episode=meta.get('episode'), line=meta.get('line'), role=meta.get('role'), text=meta.get('text'))


def serve(title, groups_provider, static_root, log, port=8765):
    static_root = pathlib.Path(static_root).resolve()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype='application/json; charset=utf-8'):
            data = body if isinstance(body, bytes) else body.encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
            if path == '/':
                page = PAGE.replace('__TITLE__', title).replace('__REASONS__', json.dumps(REASONS))
                return self._send(200, page, 'text/html; charset=utf-8')
            if path == '/api/groups':
                return self._send(200, json.dumps(groups_provider(), ensure_ascii=False))
            if path == '/api/state':
                flat = {k: {**ev, 'word_indexes': word_indexes(ev)} for k, ev in log.verdicts_by_take().items()}
                return self._send(200, json.dumps(flat, ensure_ascii=False))
            if path.startswith('/files/'):
                target = (static_root / path[len('/files/'):]).resolve()
                if static_root in target.parents and target.is_file():
                    return self._send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or 'application/octet-stream')
            self._send(404, '{}')

        def do_POST(self):
            if self.path != '/api/verdict':
                return self._send(404, '{}')
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))).decode('utf-8'))
            maps = {it['take_id']: it.get('written_words') for g in groups_provider() for it in g['items']}
            ev = record(log, body, maps.get(body.get('take_id')))
            flat = {**ev, 'word_indexes': word_indexes(ev)}
            self._send(200, json.dumps(flat, ensure_ascii=False))

    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'review page: http://127.0.0.1:{port}/   (Ctrl+C to stop)', flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
