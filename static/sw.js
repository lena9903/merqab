const CACHE_NAME = 'garbage-classifier-v1';
// قائمة بالملفات التي سيتم تخزينها مؤقتًا
const urlsToCache = [
  '/',
  '/map',
  '/camera',
  '/static/manifest.json' 
];

// عند "تثبيت" السيرفس وركر، قم بفتح الـ cache وخزن الملفات
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        console.log('Opened cache');
        return cache.addAll(urlsToCache);
      })
  );
});

// عند طلب أي ملف، ابحث في الـ cache أولاً
self.addEventListener('fetch', event => {
  event.respondWith(
    caches.match(event.request)
      .then(response => {
        // إذا وجدناه في الـ cache، أرجعه
        if (response) {
          return response;
        }
        // إذا لم نجده، اطلبه من الشبكة
        return fetch(event.request);
      }
    )
  );
});