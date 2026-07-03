// Update Context (Location)
function updateZone(locationId) {
    if (locationId === "") locationId = 0; // Treat empty as Outside

    fetch('/api/context-update', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ zone_id: locationId })
    }).then(res => res.json()).then(data => {
        if (data.status === 'logout') {
            window.location.href = '/logout?reason=PolicyViolation';
            return;
        }
        location.reload();
    });
}

function startVerification() {
    const selector = document.getElementById('zone-selector');
    const zoneId = selector.value;
    if (zoneId === "" || zoneId === undefined) {
        alert("Please select a destination Hub location first.");
        return;
    }

    // Provide immediate feedback
    console.log("Initiating Hub Transition to Zone ID:", zoneId);

    const modal = document.getElementById('verification-modal');
    if (modal) {
        modal.style.display = 'flex';
        resetVerificationUI(); // Ensure clean state
    } else {
        console.error("Critical Failure: Verification Modal not found in DOM.");
    }
}

function closeVerificationModal() {
    document.getElementById('verification-modal').style.display = 'none';
    // Reset state for next time
    resetVerificationUI();
}

function resetVerificationUI() {
    const btnBadge = document.getElementById('btn-scan-badge');
    const btnFinger = document.getElementById('btn-scan-finger');
    const stepFinger = document.getElementById('step-fingerprint');
    const scannerBadge = document.getElementById('badge-scanner');
    const scannerFinger = document.getElementById('fingerprint-scanner');

    btnBadge.innerText = "Initialize Scan";
    btnBadge.disabled = false;
    btnBadge.style.background = "";
    scannerBadge.classList.remove('success-flash');

    btnFinger.innerText = "Authenticate";
    btnFinger.disabled = false;
    btnFinger.style.background = "";
    scannerFinger.classList.remove('success-flash');

    stepFinger.style.opacity = '0.3';
    stepFinger.style.pointerEvents = 'none';
}

function scanBadge() {
    const beam = document.querySelector('#badge-scanner .scanner-beam');
    const container = document.getElementById('badge-scanner');
    const btn = document.getElementById('btn-scan-badge');

    beam.style.display = 'block';
    btn.innerText = "Scanning Token...";
    btn.disabled = true;

    setTimeout(() => {
        beam.style.display = 'none';
        container.classList.add('success-flash');
        btn.innerText = "Token Validated";
        btn.style.background = "var(--success-color)";

        const nextStep = document.getElementById('step-fingerprint');
        nextStep.style.opacity = '1';
        nextStep.style.pointerEvents = 'all';
    }, 2000);
}

function scanFingerprint() {
    const pulse = document.querySelector('#fingerprint-scanner .pulse-circle');
    const container = document.getElementById('fingerprint-scanner');
    const btn = document.getElementById('btn-scan-finger');

    pulse.style.display = 'block';
    btn.innerText = "Analyzing Hash...";
    btn.disabled = true;

    setTimeout(() => {
        pulse.style.display = 'none';
        container.classList.add('success-flash');
        btn.innerText = "Identity Confirmed";
        btn.style.background = "var(--success-color)";

        setTimeout(() => {
            const zoneId = document.getElementById('zone-selector').value;
            closeVerificationModal();
            updateZone(zoneId);
        }, 1000);
    }, 2000);
}

function updateTime(hour) {
    const timeDisplay = document.getElementById('sim-time');
    if (timeDisplay) timeDisplay.innerText = hour + ":00";

    fetch('/api/context-update', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sim_hour: hour })
    }).then(res => res.json()).then(data => {
    });
}

// Poll for status
function fetchStatus() {
    fetch('/api/context-status').then(res => res.json()).then(data => {
        // Update Display
        const locBadge = document.getElementById('sim-location');
        if (locBadge) {
            locBadge.innerText = data.location;
            locBadge.className = data.location !== "OUT" ? "status-badge status-active" : "status-badge status-out";
        }
        const selector = document.getElementById('zone-selector');
        // Only update selector if user is NOT currently interacting/choosing or verifying
        const modal = document.getElementById('verification-modal');
        const isVerifying = modal && modal.style.display === 'flex';

        if (selector && data.zone_id && !isVerifying) {
            // Only sync if the panel is closed or if the value hasn't been changed by user lately
            selector.value = data.zone_id;
        }

        // Time
        const timeDisplay = document.getElementById('sim-time');
        if (timeDisplay) timeDisplay.innerText = data.display_time;
        const slider = document.getElementById('time-slider');
        if (slider) {
            slider.value = data.sim_hour;
            slider.disabled = data.use_real_time;
            slider.style.opacity = data.use_real_time ? "0.5" : "1";
        }

        // Update real-time toggle state
        const toggle = document.getElementById('real-time-toggle-sim');
        if (toggle) toggle.checked = data.use_real_time;
    });
}

function toggleRealTimeSync(enabled) {
    fetch('/api/context-update', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ use_real_time: enabled })
    }).then(res => res.json()).then(data => {
        fetchStatus(); // Refresh UI to match new mode
    });
}

document.addEventListener("DOMContentLoaded", () => {
    fetchStatus();
    // Poll every 10 seconds to keep real-time sync updated
    setInterval(fetchStatus, 10000);
});
