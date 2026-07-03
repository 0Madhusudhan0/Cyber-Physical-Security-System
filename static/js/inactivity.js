// Inactivity Timer
let inactivityTimer;
let warningTimer;
let countdownInterval;
const WARNING_TIME = 10; // Show warning 10 seconds before timeout

function resetInactivityTimer() {
    clearTimeout(inactivityTimer);
    clearTimeout(warningTimer);
    clearInterval(countdownInterval); // Stop any running countdown

    // Hide modal if open (Auto-dismiss on activity)
    const modal = document.getElementById('inactivity-warning');
    if (modal) modal.style.display = 'none';

    // Read timeout from body attribute (passed from backend policy)
    // Default to 60 seconds if not specified
    const body = document.body;
    let timeoutSeconds = parseInt(body.getAttribute('data-timeout')) || 60;

    // For demo purposes, we treat the policy value as seconds
    const timeoutMs = timeoutSeconds * 1000;
    const warningMs = Math.max(0, timeoutMs - (WARNING_TIME * 1000));

    // Show warning before timeout
    warningTimer = setTimeout(showInactivityWarning, warningMs);

    // Auto-logout on timeout
    inactivityTimer = setTimeout(() => {
        window.location.href = '/logout?reason=Inactivity%20Timeout';
    }, timeoutMs);
}

function showInactivityWarning() {
    const modal = document.getElementById('inactivity-warning');
    if (modal) {
        modal.style.display = 'flex';
        startCountdown();
    }
}

function startCountdown() {
    let seconds = WARNING_TIME;
    const countdownEl = document.getElementById('countdown-seconds');
    if (countdownEl) countdownEl.innerText = seconds;

    clearInterval(countdownInterval); // Ensure no duplicate intervals
    countdownInterval = setInterval(() => {
        seconds--;
        if (countdownEl) countdownEl.innerText = seconds;
        if (seconds <= 0) {
            clearInterval(countdownInterval);
            // Force logout if timer hasn't fired yet
            window.location.href = '/logout?reason=Inactivity%20Timeout';
        }
    }, 1000);
}

function dismissWarning() {
    const modal = document.getElementById('inactivity-warning');
    if (modal) modal.style.display = 'none';
    resetInactivityTimer();
}

// Track user activity
['mousedown', 'keydown', 'scroll', 'touchstart'].forEach(event => {
    document.addEventListener(event, resetInactivityTimer, true);
});

// Initialize on page load
document.addEventListener('DOMContentLoaded', resetInactivityTimer);
