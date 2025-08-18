// static/sw.js
const CACHE_NAME = 'garbage-classifier-v1';
const urlsToCache = [ '/', '/map', '/camera' ];

// --- Install listener (same as before) ---
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(urlsToCache))
  );
});

// --- Fetch listener (same as before) ---
self.addEventListener('fetch', event => {
  event.respondWith(
    caches.match(event.request).then(response => response || fetch(event.request))
  );
});

// --- NEW: Push event listener ---
// This runs when a push notification is received from the server
self.addEventListener('push', event => {
    const data = event.data.json(); // Get the message data from the server
    const options = {
        body: data.body,
        icon: '/static/icon-192.png', // The icon to show
        badge: '/static/icon-192.png',
        data: {
            url: data.url // Attach the URL to open
        }
    };

    event.waitUntil(
        self.registration.showNotification(data.title, options)
    );
});

// --- NEW: Notification click listener ---
// This runs when the user clicks on the notification
self.addEventListener('notificationclick', event => {
    event.notification.close(); // Close the notification
    // Open the URL that was sent with the notification
    event.waitUntil(
        clients.openWindow(event.notification.data.url)
    );
});