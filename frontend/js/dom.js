export const dom = {
    // Layout
    sidebar: document.querySelector('.sidebar'),
    toggleSidebarBtn: document.getElementById('toggle-sidebar-btn'),

    // Auth
    authScreen: document.getElementById('auth-screen'),
    appScreen: document.getElementById('app-container'),
    loginForm: document.getElementById('login-form'),
    loginBtn: document.getElementById('login-btn'),
    passwordInput: document.getElementById('password-input'),
    authError: document.getElementById('auth-error'),
    lockBtn: document.getElementById('lock-btn'),
    forgotBtn: document.getElementById('forgot-password-btn'),
    
    // Memory
    memMonitor: document.getElementById('memory-monitor'),
    unloadModelBtn: document.getElementById('unload-model-btn'),
    memUsed: document.getElementById('mem-used'),
    memTotal: document.getElementById('mem-total'),
    memPercent: document.getElementById('mem-percent'),
    
    // i18n
    langBtn: document.getElementById('lang-btn'),
    langText: document.getElementById('lang-text'),
    
    // Chat UI
    newChatBtn: document.getElementById('new-chat-btn'),
    chatList: document.getElementById('chat-list'),
    welcomeScreen: document.getElementById('welcome-screen'),
    messagesContainer: document.getElementById('messages-container'),
    messageInput: document.getElementById('message-input'),
    sendBtn: document.getElementById('send-btn'),
    chatWindow: document.getElementById('chat-window'),
    stopBtn: document.getElementById('stop-btn'),
    thinkingToggle: document.getElementById('thinking-toggle'),
    
    // Model Selection UI
    modelSelectBtn: document.getElementById('model-select-btn'),
    currentModelName: document.getElementById('current-model-name'),
    modelSelectModal: document.getElementById('model-select-modal'),
    closeModelSelectBtn: document.getElementById('close-model-select-btn'),
    modelSelectionList: document.getElementById('model-selection-list'),
    openDownloadModalFromSelect: document.getElementById('open-download-modal-from-select'),
    
    // Download Modal UI
    openDownloadModalBtn: document.getElementById('open-download-modal-btn'),
    downloadModal: document.getElementById('download-modal'),
    startDownloadBtn: document.getElementById('start-download-btn'),
    repoInput: document.getElementById('repo-input'),
    progressContainer: document.getElementById('progress-container'),
    progressStatus: document.getElementById('progress-status'),
    progressPercent: document.getElementById('progress-percent'),
    progressBarFill: document.getElementById('progress-bar-fill'),
    cancelDownloadBtn: document.getElementById('cancel-download-btn'),
    closeDownloadModalIconBtn: document.getElementById('close-download-modal-icon-btn'),
    downloadedModelsList: document.getElementById('downloaded-models-list'),
    
    // Global Progress UI
    globalDownloadIndicator: document.getElementById('global-download-indicator'),
    globalDownloadPercent: document.getElementById('global-download-percent'),
    globalDownloadFill: document.getElementById('global-download-fill'),
    globalDownloadName: document.getElementById('global-download-name')
};
