import { dom } from './dom.js';
import { t } from './i18n.js';
import { loadModels } from './models.js';

let downloadPollInterval = null;

export async function checkDownloadStatus() {
    try {
        const res = await fetch('/api/models/download-status');
        if (!res.ok) return;
        const downloads = await res.json();

        if (downloads.length === 0) {
            if (dom.globalDownloadIndicator) dom.globalDownloadIndicator.classList.add('hidden');
            if (dom.progressContainer) dom.progressContainer.classList.add('hidden');
            if (dom.cancelDownloadBtn) dom.cancelDownloadBtn.classList.add('hidden');
            if (dom.startDownloadBtn && dom.repoInput && dom.repoInput.value.trim().length > 0) dom.startDownloadBtn.classList.remove('hidden');
            if (dom.repoInput) dom.repoInput.disabled = false;
            
            document.querySelectorAll('.resume-btn').forEach(btn => {
                btn.disabled = false;
                btn.innerHTML = '<i class="fa-solid fa-play"></i>';
            });

            if (downloadPollInterval) {
                clearInterval(downloadPollInterval);
                downloadPollInterval = null;
            }
            return;
        }

        const d = downloads[0];
        
        if (dom.progressContainer) dom.progressContainer.classList.remove('hidden');
        if (dom.cancelDownloadBtn) dom.cancelDownloadBtn.classList.remove('hidden');
        if (dom.startDownloadBtn) dom.startDownloadBtn.classList.add('hidden');
        if (dom.repoInput) dom.repoInput.disabled = true;

        document.querySelectorAll('.resume-btn').forEach(btn => {
            btn.disabled = true;
            if (btn.getAttribute('data-repo') === d.repo_id) {
                btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';
            }
        });
        
        if (d.status && dom.progressStatus) dom.progressStatus.innerText = d.status;
        if (d.progress !== undefined) {
            const p = Number(d.progress).toFixed(2);
            if (dom.progressBarFill) dom.progressBarFill.style.width = `${p}%`;
            if (dom.progressPercent) dom.progressPercent.innerText = `${p}%`;
            
            if (dom.globalDownloadIndicator) dom.globalDownloadIndicator.classList.remove('hidden');
            if (dom.globalDownloadPercent) dom.globalDownloadPercent.innerText = `${p}%`;
            if (dom.globalDownloadFill) dom.globalDownloadFill.style.width = `${p}%`;
            if (dom.globalDownloadName) dom.globalDownloadName.innerText = d.repo_id;
        }

        if (d.done) {
            if (dom.globalDownloadIndicator) dom.globalDownloadIndicator.classList.add('hidden');
            alert(`${d.repo_id} download completed!`);
            loadModels();
            if (dom.downloadModal) dom.downloadModal.classList.add('hidden');
            
            await fetch('/api/models/download-status/clear', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ repo_id: d.repo_id })
            });
        } else if (d.error) {
            alert(`Download error (${d.repo_id}): ` + d.error);
            if (dom.globalDownloadIndicator) dom.globalDownloadIndicator.classList.add('hidden');
            await fetch('/api/models/download-status/clear', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ repo_id: d.repo_id })
            });
            if (dom.startDownloadBtn && dom.repoInput && dom.repoInput.value.trim().length > 0) dom.startDownloadBtn.classList.remove('hidden');
            if (dom.repoInput) dom.repoInput.disabled = false;
        }
    } catch (e) {
        console.error("Polling error:", e);
    }
}

export function startDownloadPolling() {
    if (!downloadPollInterval) {
        checkDownloadStatus();
        downloadPollInterval = setInterval(checkDownloadStatus, 1000);
    }
}

export function stopDownloadPolling() {
    if (downloadPollInterval) {
        clearInterval(downloadPollInterval);
        downloadPollInterval = null;
    }
}

export async function handleStartDownload() {
    if (!dom.repoInput) return;
    const repo_id = dom.repoInput.value.trim();
    if (!repo_id) return;

    if (dom.startDownloadBtn) dom.startDownloadBtn.classList.add('hidden');
    dom.repoInput.disabled = true;

    try {
        const response = await fetch('/api/models/download', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repo_id })
        });
        const data = await response.json();
        
        if (data.error) {
            alert(t("error") + ": " + data.error);
            if (dom.startDownloadBtn && dom.repoInput && dom.repoInput.value.trim().length > 0) dom.startDownloadBtn.classList.remove('hidden');
            dom.repoInput.disabled = false;
        } else {
            startDownloadPolling();
        }
    } catch (e) {
        console.error(e);
        alert(t("download_error"));
        if (dom.startDownloadBtn && dom.repoInput && dom.repoInput.value.trim().length > 0) dom.startDownloadBtn.classList.remove('hidden');
        dom.repoInput.disabled = false;
    }
}

export async function handleCancelDownload() {
    if (!dom.repoInput) return;
    const repo_id = dom.repoInput.value.trim();
    if (!repo_id) return;
    try {
        await fetch('/api/models/cancel-download', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ repo_id })
        });
        setTimeout(() => {
            if (dom.openDownloadModalBtn) dom.openDownloadModalBtn.click();
        }, 500);
    } catch (e) {
        console.error("Error sending cancellation request:", e);
    }
}
