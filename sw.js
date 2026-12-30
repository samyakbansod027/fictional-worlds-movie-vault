const CACHE='fictional-worlds-v9';
const CORE=['./','./index.html','./manifest.webmanifest','./icon.svg'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key.startsWith('fictional-worlds-v')&&key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET')return;
  const url=new URL(event.request.url);
  if(url.origin!==location.origin)return;
  const isPage=event.request.mode==='navigate'||url.pathname.endsWith('/index.html')||url.pathname.endsWith('/');
  if(isPage){
    event.respondWith(fetch(event.request).then(async response=>{
      // Finish the cache write before the navigation response settles, so an immediate offline reload
      // cannot race the service worker's best-effort background cache operation.
      if(response.ok){try{const cache=await caches.open(CACHE);await cache.put(event.request,response.clone())}catch{}}
      return response;
    }).catch(()=>caches.match(event.request).then(hit=>hit||caches.match('./index.html'))));
    return;
  }
  event.respondWith(caches.match(event.request).then(hit=>hit||fetch(event.request).then(async response=>{
    if(response.ok){try{const cache=await caches.open(CACHE);await cache.put(event.request,response.clone())}catch{}}
    return response;
  })));
});