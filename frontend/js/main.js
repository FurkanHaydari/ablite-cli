import { dom } from './dom.js';
import { initTranslations, toggleLanguage } from './i18n.js';
import { checkAuthStatus, handleLogin, handleLogout, handleForgotPassword } from './auth.js';
import { loadModels } from './models.js';
import { handleStartDownload, handleCancelDownload, startDownloadPolling } from './download.js';
import { newChat, sendMessage, stopGeneration, handleMessageInputResize, handleMessagesContainerClick } from './chat.js';

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize i18n
    initTranslations();
    if (dom.langBtn) {
        dom.langBtn.addEventListener('click', toggleLanguage);
    }

    // 2. Auth Events
    checkAuthStatus();
    if (dom.loginForm) dom.loginForm.addEventListener('submit', handleLogin);
    if (dom.forgotBtn) dom.forgotBtn.addEventListener('click', handleForgotPassword);
    if (dom.lockBtn) dom.lockBtn.addEventListener('click', handleLogout);

    window.addEventListener('pagehide', () => {
        navigator.sendBeacon('/api/auth/logout');
    });

    // 3. Model Events
    if (dom.modelSelectBtn) {
        dom.modelSelectBtn.addEventListener('click', () => {
            dom.modelSelectModal.classList.remove('hidden');
        });
    }
    if (dom.closeModelSelectBtn) {
        dom.closeModelSelectBtn.addEventListener('click', () => {
            dom.modelSelectModal.classList.add('hidden');
        });
    }

    // Download Events
    if (dom.openDownloadModalFromSelect) {
        dom.openDownloadModalFromSelect.addEventListener('click', () => {
            dom.modelSelectModal.classList.add('hidden');
            dom.downloadModal.classList.remove('hidden');
        });
    }
    if (dom.openDownloadModalBtn) {
        dom.openDownloadModalBtn.addEventListener('click', () => {
            dom.downloadModal.classList.remove('hidden');
            loadModels();
        });
    }
    if (dom.closeDownloadModalIconBtn) {
        dom.closeDownloadModalIconBtn.addEventListener('click', () => {
            dom.downloadModal.classList.add('hidden');
        });
    }
    if (dom.cancelDownloadBtn) {
        dom.cancelDownloadBtn.addEventListener('click', handleCancelDownload);
    }
    if (dom.startDownloadBtn) {
        dom.startDownloadBtn.addEventListener('click', handleStartDownload);
    }
    const sidebarToggleBtn = document.getElementById('toggle-sidebar-btn');
    const sidebarEl = document.querySelector('.sidebar');
    if (sidebarToggleBtn && sidebarEl) {
        sidebarToggleBtn.addEventListener('click', () => {
            sidebarEl.classList.toggle('collapsed');
        });
    }
    if (dom.repoInput) {
        dom.repoInput.addEventListener('input', (e) => {
            if (!dom.repoInput.disabled && dom.startDownloadBtn) {
                if (e.target.value.trim().length > 0) {
                    dom.startDownloadBtn.classList.remove('hidden');
                } else {
                    dom.startDownloadBtn.classList.add('hidden');
                }
            }
        });
        dom.repoInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && dom.repoInput.value.trim().length > 0 && !dom.repoInput.disabled) {
                e.preventDefault();
                handleStartDownload();
            }
        });
    }

    // 4. Chat Events
    if (dom.newChatBtn) dom.newChatBtn.addEventListener('click', newChat);
    if (dom.messagesContainer) dom.messagesContainer.addEventListener('click', handleMessagesContainerClick);
    if (dom.messageInput) {
        dom.messageInput.addEventListener('input', handleMessageInputResize);
        dom.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    }
    if (dom.sendBtn) dom.sendBtn.addEventListener('click', sendMessage);
    if (dom.stopBtn) dom.stopBtn.addEventListener('click', stopGeneration);
    
    // 5. Memory Management
    if (dom.unloadModelBtn) {
        dom.unloadModelBtn.addEventListener('click', async () => {
            const originalHTML = dom.unloadModelBtn.innerHTML;
            dom.unloadModelBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i>';
            stopGeneration(); // Stop any ongoing streams
            try {
                const res = await fetch('/api/model/unload', { method: 'POST', headers: { 'Content-Type': 'application/json' }});
                if (res.ok) {
                    dom.unloadModelBtn.innerHTML = '<i class="fa-solid fa-check"></i>';
                } else {
                    dom.unloadModelBtn.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i>';
                }
            } catch (e) {
                console.error("Failed to unload model:", e);
                dom.unloadModelBtn.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i>';
            }
            setTimeout(() => { dom.unloadModelBtn.innerHTML = originalHTML; }, 2000);
        });
    }
});
