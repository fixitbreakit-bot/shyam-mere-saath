'use strict';
const CACHE = 'ips-shyam-offline-v1-de1ceb3a';
const root = new URL('./', self.location.href);
const pageURL = new URL('index.html', root).href;
const audioURL = new URL('album.mp3', root).href;
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
async function fromSavedAudio(request, saved) {
  const range = request.headers.get('range');
  if (!range) return saved;
  const blob = await saved.blob();
  const size = blob.size;
  const match = /^bytes=(\d*)-(\d*)$/i.exec(range.trim());
  const invalid = () => new Response(null, {status:416, headers:{'Content-Range':`bytes */${size}`}});
  if (!match || (!match[1] && !match[2])) return invalid();
  let start, end;
  if (!match[1]) {const suffix = Number(match[2]); if (!suffix) return invalid(); start = Math.max(size-suffix,0); end=size-1;}
  else {start=Number(match[1]); end=match[2]?Math.min(Number(match[2]),size-1):size-1;}
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start<0 || start>=size || end<start) return invalid();
  return new Response(blob.slice(start,end+1,'audio/mpeg'), {status:206, headers:{'Content-Type':'audio/mpeg','Accept-Ranges':'bytes','Content-Range':`bytes ${start}-${end}/${size}`,'Content-Length':String(end-start+1)}});
}
self.addEventListener('fetch',event=>{
  const req=event.request, url=new URL(req.url);
  if(req.method!=='GET'||url.origin!==root.origin) return;
  if(req.mode==='navigate'&&(url.pathname===root.pathname||url.pathname===new URL(pageURL).pathname)) {
    event.respondWith((async()=>{
      const saved=await caches.open(CACHE).then(c=>c.match(pageURL)).catch(()=>null);
      if(saved)return saved;
      return fetch(req);
    })());
  } else if(url.href===audioURL) {
    event.respondWith((async()=>{
      const saved=await caches.open(CACHE).then(c=>c.match(audioURL)).catch(()=>null);
      return saved ? fromSavedAudio(req,saved) : fetch(req);
    })());
  }
});
