import { dom } from './dom.js';
import { t } from './i18n.js';
import { loadModels } from './models.js';
import { startDownloadPolling, stopDownloadPolling } from './download.js';
import { loadConversations, newChat } from './chat.js';

let memoryInterval = null;

export function startMemoryMonitor() {
    if (memoryInterval) clearInterval(memoryInterval);
    if (!dom.memMonitor) return;

    dom.memMonitor.style.display = 'block';

    memoryInterval = setInterval(async () => {
        try {
            const res = await fetch('/api/memory');
            if (res.ok) {
                const data = await res.json();
                if (dom.memUsed) dom.memUsed.innerText = Number(data.used).toFixed(2);
                if (dom.memTotal) dom.memTotal.innerText = Number(data.total).toFixed(0);
                if (dom.memPercent) dom.memPercent.innerText = Number(data.percent).toFixed(2);

                if (data.percent > 90) dom.memMonitor.style.color = 'var(--danger-color)';
                else dom.memMonitor.style.color = 'var(--text-secondary)';

                if (data.exit) {
                    clearInterval(memoryInterval);
                    alert(t("mem_alert"));
                    if (dom.lockBtn) dom.lockBtn.click();
                }
            }
        } catch (e) {
            // If it fails, maybe the server shut down already.
            clearInterval(memoryInterval);
        }
    }, 1000);
}

export function stopMemoryMonitor() {
    if (memoryInterval) {
        clearInterval(memoryInterval);
        memoryInterval = null;
    }
    if (dom.memMonitor) dom.memMonitor.style.display = 'none';
}

export async function checkAuthStatus() {
    try {
        const res = await fetch('/api/auth/status');
        const data = await res.json();
        if (data.unlocked) {
            if (dom.authScreen) dom.authScreen.classList.add('hidden');
            if (dom.appScreen) dom.appScreen.classList.remove('hidden');
            loadConversations();
            loadModels();
            startMemoryMonitor();
            startDownloadPolling();
        }
    } catch (e) { console.error("Check Auth Status Failed", e); }
}

export async function handleLogin(e) {
    e.preventDefault();
    if (!dom.passwordInput) return;
    const password = dom.passwordInput.value;
    if (!password) return;

    if (dom.loginBtn) {
        dom.loginBtn.disabled = true;
        dom.loginBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> ' + t("loading");
    }

    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ password })
        });
        const data = await res.json();

        if (res.ok && !data.error) {
            if (dom.authScreen) dom.authScreen.classList.add('hidden');
            if (dom.appScreen) dom.appScreen.classList.remove('hidden');
            loadConversations();
            loadModels();
            startMemoryMonitor();
            startDownloadPolling();
        } else {
            if (dom.authError) dom.authError.innerText = t(data.error) || t("ERR_INVALID_PASSWORD");
        }
    } catch (e) {
        if (dom.authError) dom.authError.innerText = t("ERR_CONNECTION");
    } finally {
        if (dom.loginBtn) {
            dom.loginBtn.disabled = false;
            dom.loginBtn.innerHTML = '<i class="fa-solid fa-lock-open"></i> ' + t("login_btn");
        }
    }
}

export async function handleLogout() {
    stopMemoryMonitor();
    stopDownloadPolling();
    await fetch('/api/auth/logout', { method: 'POST' });
    if (dom.appScreen) dom.appScreen.classList.add('hidden');
    if (dom.authScreen) dom.authScreen.classList.remove('hidden');
    if (dom.passwordInput) dom.passwordInput.value = '';
    if (dom.authError) dom.authError.innerText = '';
    
    newChat(); // Reset chat state
    
    if (dom.chatList) dom.chatList.innerHTML = '';
}

export async function handleForgotPassword() {
    if (confirm(t("reset_confirm"))) {
        try {
            const res = await fetch('/api/auth/wipe', { method: 'POST' });
            if (res.ok) {
                alert(t("reset_success"));
                window.location.reload();
            } else {
                alert(t("reset_error"));
            }
        } catch (e) {
            alert(t("reset_error"));
        }
    }
}
