// Run in the built-in browser right after navigating to https://www.youtube.com/watch?v=<id> (javascript_tool).
// Opens the page's own "Show transcript" panel, reads every segment and POSTs the full transcript to the local
// sink (tools/transcript_sink.py on 127.0.0.1:8765), returning only a one-line status so nothing large enters
// the conversation. Set CHANNEL before running. Same page logic as the skill's transcript_extract.js.
const CHANNEL = 'TheLallantop';
const sleep = ms => new Promise(r => setTimeout(r, ms)); await sleep(2500);
const vid = new URLSearchParams(location.search).get('v');
let status;
if (document.body.innerText.includes('Members-only content')) status = 'MEMBERS';
else {
  const html = document.documentElement.innerHTML;
  const date = (html.match(/"publishDate":"([^"]+)"/) || [])[1] || '';
  document.querySelector('#description-inline-expander #expand, tp-yt-paper-button#expand')?.click(); await sleep(500);
  const desc = (document.querySelector('#description-inline-expander, #description')?.innerText || '').replace(/\s+/g, ' ').slice(0, 1500);
  [...document.querySelectorAll('button')].find(b => /Show transcript/i.test(b.innerText))?.click();
  let segs = [];
  for (let i = 0; i < 15; i++) { await sleep(1000); segs = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')]; if (segs.length) break; }
  // long transcripts render lazily: scroll the panel until the count stops growing
  const panel = segs[0]?.closest('#segments-container, ytd-transcript-segment-list-renderer, #body') || null;
  for (let k = 0, last = -1; panel && k < 60 && segs.length !== last; k++) {
    last = segs.length; panel.scrollTop = panel.scrollHeight; segs[segs.length - 1]?.scrollIntoView(); await sleep(400);
    segs = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')];
  }
  const T = segs.map(s => {
    const t = s.innerText.replace(/\s+/g, ' ').trim();
    const m = t.match(/^(\d+:\d+(?::\d+)?)\s+(?:[\d a-z,]+?(?:seconds?|minutes?|hours?)\s)?(.*)$/);
    return m ? [m[1], m[2]] : ['', t];
  });
  if (!T.length) status = 'NO_TRANSCRIPT';
  else {
    const r = await fetch('http://127.0.0.1:8765/save', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: vid, channel: CHANNEL, date, title: document.title.replace(/ - YouTube$/, ''), desc, segs: T }) })
      .then(x => x.json()).catch(e => ({ ok: false, err: String(e) }));
    status = r.ok ? 'SAVED ' + r.segs : 'POST_FAIL ' + r.err;
  }
}
vid + ' ' + status;
