// Run in the built-in browser right after navigating to https://www.youtube.com/watch?v=<id> (javascript_tool).
// Opens the page's own "Show transcript" panel and returns a compact extract instead of the whole transcript.
// Adapted from the Automobiles / Time-Cycles skill of the same name (same page logic, politics keywords).
// MODE:
//  'politics' (default) = opening framing (first ~12 segments) + prediction / claim / accusation keyword hits in
//                         English and Devanagari-Hinglish + closing lines. Best for news shows, analysis, interviews.
//  'full'               = everything (long interviews are huge; slice T instead, e.g. T.slice(0, 70)).
const MODE = 'politics';
const CAP = 3600;
const sleep = ms => new Promise(r => setTimeout(r, ms)); await sleep(3000);
if (document.body.innerText.includes('Members-only content')) { 'MEMBERS ONLY' } else {
  document.querySelector('#description-inline-expander #expand, tp-yt-paper-button#expand')?.click(); await sleep(700);
  const desc = (document.querySelector('#description-inline-expander, #description')?.innerText || '').replace(/\s+/g, ' ').slice(0, 300);
  const date = (document.documentElement.innerHTML.match(/"publishDate":"([^"]+)"/) || [])[1] || '?';
  [...document.querySelectorAll('button')].find(b => /Show transcript/i.test(b.innerText))?.click();
  let segs = []; for (let i = 0; i < 15; i++) { await sleep(1000); segs = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')]; if (segs.length) break; }
  const T = segs.map(s => s.innerText.replace(/\s+/g, ' ').trim().replace(/^(\d+:\d+(:\d+)?)\s+[\d a-z,]+?(seconds?|minutes?|hours?)\s/, '[$1] '));
  let body;
  if (!T.length) body = 'NO TRANSCRIPT';
  else if (MODE === 'full') body = T.join(' ');
  else {
    const kw = /predict|will win|will lose|seats?|majority|exit poll|survey|vote share|government will|alliance|wave|anti.?incumbency|caste|equation|i think|my view|clearly|truth|lie|propaganda|fake|allegation|accus|corrupt|resign|सीट|सीटें|बहुमत|जीतेगी|जीतेंगे|हारेगी|हारेंगे|सरकार बनेगी|सरकार बनाएगी|लहर|एग्जिट पोल|सर्वे|वोट शेयर|समीकरण|जाति|गठबंधन|मेरा मानना|मुझे लगता|मेरी राय|साफ है|सच|झूठ|आरोप|प्रोपेगेंडा|भ्रष्टाचार|इस्तीफा|वोट चोरी|धांधली|नाराज|मुद्दा|बेरोजगारी|महंगाई/i;
    const head = T.slice(0, 12).join(' ');
    const tail = T.slice(-20).join(' ');
    const hits = T.slice(12, -20).filter(t => kw.test(t)).join(' ');
    body = 'HEAD: ' + head.slice(0, 900) + '\nHITS: ' + hits.slice(0, 1600) + '\nEND: ' + tail.slice(-1100);
  }
  document.title.slice(0, 70) + ' | ' + date.slice(0, 10) + ' | segs=' + T.length + '\nDESC: ' + desc + '\n' + body.slice(0, CAP);
}
