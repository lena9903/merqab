// static/push.js

const VAPID_PUBLIC_KEY = 'MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEcAYpOrxEnzKyGbRgxvkXWUnpyQZKxoQn492R7xOhr6Qa0+damtpj8Af/AWxdvrWTdEJi9Q3gakQoEC+g3zczZg==';

// Helper function to convert the key
function urlBase64ToUint8Array(base64String) {
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);
    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

// Main function to subscribe the user
async function subscribeUser() {
    try {
        const registration = await navigator.serviceWorker.ready;
        const subscription = await registration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: urlBase64ToUint8Array(VAPID_PUBLIC_KEY)
        });

        console.log('User is subscribed:', subscription);

        // Send the subscription object to our Flask server
        await fetch('/subscribe', {
            method: 'POST',
            body: JSON.stringify(subscription),
            headers: {
                'Content-Type': 'application/json'
            }
        });
    } catch (error) {
        console.error('Failed to subscribe the user: ', error);
    }
}

// Function to ask for permission
function askForNotificationPermission() {
    Notification.requestPermission().then(permission => {
        if (permission === 'granted') {
            console.log('Notification permission granted.');
            subscribeUser();
        }
    });
}

// You can call this function when the user clicks a "Enable Notifications" button
// For now, let's just call it when the page loads for testing.
askForNotificationPermission();