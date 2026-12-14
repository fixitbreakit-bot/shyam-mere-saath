import base64, hashlib, re, sys
from pathlib import Path

SOURCE = 'fc577af13ccfa239c084258c6f9dd76814378eb2639ea39882ce396a6e97bb04'
AUDIO = 'de1ceb3a7398e4e66ebe62e66c147dc1db233ab3e6157cf63be9d4838807beb1'
HTML = 'f353f8ce11fdc7a5b725da9caa6ec340b639e6cd30400b0197a09d63ea709341'

def verify(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('File fingerprint differs from verified original; no deployment.')

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected original HTML structure; no deployment.')
    return text.replace(old, new, 1)

source = Path(sys.argv[1]).read_bytes()
verify(source, SOURCE)
page = source.decode('utf-8')
match = re.search(r'data:audio/mpeg;base64,([A-Za-z0-9+/=]+)',page)
if match is None:
    raise ValueError('Missing album audio.')
audio = base64.b64decode(match[1], validate=True)
verify(audio, AUDIO)
page = once(page, match[0], 'album.mp3')
page = once(page, '</style>', '#offline{margin:10px 0 0;padding:10px 14px;border:1px solid #705131;border-radius:8px;background:#2c231b;color:#f5ce8a;font:600 15px/1.4 system-ui;cursor:pointer;width:100%}#offline:disabled{opacity:.65;cursor:default}#offline-note{font:13px/1.4 system-ui;color:#dcc7a8;margin:6px 0 0}#offline-note:empty{display:none}</style>')
page = once(page, '</header>', '</header><button type="button" id="offline" hidden>Save for offline listening</button><p id="offline-note" aria-live="polite"></p>')
page = once(page, 'Tap play to begin. If you see Error, open Sing Along by Song in the gift ZIP.', 'Tap play to begin.')
page = once(page, '</script>', '''// Optional browser-local offline storage. Playback remains independent of it.
const offlineButton=document.getElementById('offline'),offlineNote=document.getElementById('offline-note');
const albumCache='ips-shyam-offline-v1-de1ceb3a';
const pageURL=new URL('index.html',location.href).href,albumURL=new URL('album.mp3',location.href).href;
const albumBytes=32307034;
async function setupOffline(){
  if(!('serviceWorker' in navigator)||!('caches' in window)||!window.isSecureContext){return;}
  try {
    if(!await navigator.serviceWorker.getRegistration())await navigator.serviceWorker.register('./sw.js');
    const registration=await navigator.serviceWorker.ready;
    if(!registration.active)return;
    const cache=await caches.open(albumCache);
    offlineButton.hidden=false;
    const saved=async()=>Boolean(await cache.match(pageURL)&&await cache.match(albumURL));
    const showSaved=()=>{offlineButton.textContent='Saved for offline listening';offlineButton.disabled=true;offlineNote.textContent='Reopen this same link in this browser. Your device may clear saved data.';};
    if(await saved()){showSaved();return;}
    offlineButton.addEventListener('click',async()=>{
      offlineButton.disabled=true;offlineButton.textContent='Saving album...';offlineNote.textContent='Keep this page open. About 32 MB will be saved.';
      try {
        const [page,album]=await Promise.all([fetch(pageURL,{cache:'no-store'}),fetch(albumURL,{cache:'no-store'})]);
        if(page.status!==200||!page.headers.get('content-type')?.includes('text/html')||album.status!==200)throw Error('Incomplete download');
        const bytes=await album.blob();
        if(bytes.size!==albumBytes)throw Error('Incomplete audio');
        await cache.put(albumURL,new Response(bytes,{headers:{'Content-Type':'audio/mpeg','Content-Length':String(albumBytes),'Accept-Ranges':'bytes'}}));
        await cache.put(pageURL,page);
        if(!await saved())throw Error('Storage unavailable');
        showSaved();
      }catch(err){await cache.delete(pageURL).catch(()=>{});await cache.delete(albumURL).catch(()=>{});offlineButton.disabled=false;offlineButton.textContent='Try saving again';offlineNote.textContent='Could not save the album. Try again in Safari or Chrome with a good connection and available storage.';}
    });
  }catch(err){ /* Unsupported or restricted browser: streaming still works. */ }
}
setupOffline();
</script>''')
page_bytes=page.encode('utf-8')
verify(page_bytes, HTML)
site=Path(sys.argv[2]);site.mkdir(parents=True,exist_ok=True)
(site/'index.html').write_bytes(page_bytes)
(site/'album.mp3').write_bytes(audio)
(site/'.nojekyll').touch()
