import { dom } from './dom.js';
import { t, updateTranslations } from './i18n.js';
import { handleLogout } from './auth.js';

export let currentConversationId = null;
let isGenerating = false;
let abortController = null;

// Configure Marked.js
marked.setOptions({
    highlight: function (code, lang) {
        const language = hljs.getLanguage(lang) ? lang : 'plaintext';
        return hljs.highlight(code, { language }).value;
    }
});

export async function loadConversations() {
    const res = await fetch('/api/conversations');
    if (!res.ok) return;
    const convs = await res.json();

    if (!dom.chatList) return;
    dom.chatList.innerHTML = '';

    convs.forEach(conv => {
        const div = document.createElement('div');
        div.className = 'chat-item' + (conv.id === currentConversationId ? ' active' : '');
        div.innerHTML = `
            <span class="chat-title"><i class="fa-regular fa-message"></i> ${conv.title}</span>
            <button class="delete-btn" title="Sohbeti Sil"><i class="fa-solid fa-trash"></i></button>
        `;

        // Delete chat
        div.querySelector('.delete-btn').addEventListener('click', async (e) => {
            e.stopPropagation();
            if (confirm("Bu sohbet silinsin mi?")) {
                await fetch(`/api/conversations/${conv.id}`, { method: 'DELETE' });
                if (currentConversationId === conv.id) {
                    newChat();
                }
                loadConversations();
            }
        });

        // Select chat
        div.addEventListener('click', () => selectChat(conv.id));
        dom.chatList.appendChild(div);
    });
}

export function newChat() {
    currentConversationId = null;
    if (dom.messagesContainer) dom.messagesContainer.innerHTML = '';
    if (dom.welcomeScreen) dom.welcomeScreen.classList.remove('hidden');
    if (dom.messagesContainer) dom.messagesContainer.classList.add('hidden');
    document.querySelectorAll('.chat-item').forEach(el => el.classList.remove('active'));
}

export async function selectChat(id) {
    currentConversationId = id;
    if (dom.welcomeScreen) dom.welcomeScreen.classList.add('hidden');
    if (dom.messagesContainer) dom.messagesContainer.classList.remove('hidden');

    document.querySelectorAll('.chat-item').forEach(el => el.classList.remove('active'));

    const res = await fetch(`/api/conversations/${id}/messages`);
    const messages = await res.json();

    if (dom.messagesContainer) dom.messagesContainer.innerHTML = '';
    messages.forEach(msg => appendMessage(msg.role, msg.content));

    scrollToBottom();
    loadConversations(); // highlight active
}

export function appendMessage(role, content) {
    if (!dom.messagesContainer) return;
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}`;

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = marked.parse(content);
    
    // Save raw content for editing
    contentDiv.dataset.raw = content;
    
    if (role === 'user') {
        const editBtn = document.createElement('button');
        editBtn.className = 'edit-btn icon-btn';
        editBtn.innerHTML = '<i class="fa-solid fa-pen"></i>';
        
        editBtn.onclick = async () => {
            const userMsgs = Array.from(dom.messagesContainer.querySelectorAll('.message.user'));
            const isLast = userMsgs[userMsgs.length - 1] === msgDiv;
            
            if (isLast && currentConversationId) {
                if (dom.messageInput) dom.messageInput.value = content;
                handleMessageInputResize();
                
                await fetch(`/api/conversations/${currentConversationId}/last_pair`, { method: 'DELETE' });
                
                let next = msgDiv.nextElementSibling;
                if (next && next.classList.contains('assistant')) {
                    next.remove();
                }
                msgDiv.remove();
            } else {
                alert("Only the very last message in the chat can be edited.");
            }
        };
        
        msgDiv.appendChild(editBtn);
    }

    msgDiv.appendChild(contentDiv);
    dom.messagesContainer.appendChild(msgDiv);
    scrollToBottom();
    return contentDiv;
}

export function scrollToBottom() {
    if (dom.chatWindow) {
        dom.chatWindow.scrollTop = dom.chatWindow.scrollHeight;
    }
}

export function handleMessageInputResize() {
    if (!dom.messageInput) return;
    dom.messageInput.style.height = 'auto';
    dom.messageInput.style.height = (dom.messageInput.scrollHeight) + 'px';
    
    if (dom.sendBtn) {
        dom.sendBtn.disabled = dom.messageInput.value.trim().length === 0;
    }
}

export function handleMessagesContainerClick(e) {
    const retryBtn = e.target.closest('.retry-btn');
    if (retryBtn) {
        const originalText = retryBtn.dataset.text;
        const botMsg = retryBtn.closest('.message.assistant');
        if (botMsg) {
            const userMsg = botMsg.previousElementSibling;
            if (userMsg && userMsg.classList.contains('user')) {
                userMsg.remove();
            }
            botMsg.remove();
        }
        if (dom.messageInput) dom.messageInput.value = originalText;
        sendMessage();
    }
}

export function stopGeneration() {
    if (abortController) {
        abortController.abort();
    }
}

export async function sendMessage() {
    if (isGenerating || !dom.messageInput) return;
    const text = dom.messageInput.value.trim();
    if (!text) return;

    dom.messageInput.value = '';
    dom.messageInput.style.height = 'auto';

    if (dom.welcomeScreen) dom.welcomeScreen.classList.add('hidden');
    if (dom.messagesContainer) dom.messagesContainer.classList.remove('hidden');

    // Add user message
    appendMessage('user', text);

    isGenerating = true;
    if (dom.sendBtn) dom.sendBtn.disabled = true;
    if (dom.messageInput) dom.messageInput.disabled = true;
    if (dom.stopBtn) dom.stopBtn.classList.remove('hidden');

    // Create empty bot message container
    const botContentDiv = appendMessage('assistant', '<span class="thinking-pulse"><i class="fa-solid fa-circle-notch fa-spin"></i> <span data-i18n="processing">Processing...</span></span>');

    abortController = new AbortController();
    const isThinking = dom.thinkingToggle ? dom.thinkingToggle.checked : false;

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: text,
                conversation_id: currentConversationId,
                thinking: isThinking
            }),
            signal: abortController.signal
        });

        if (!response.ok) {
            if (response.status === 401) {
                handleLogout(); // force logout
                return;
            }
            let errorMsg = "API Error";
            try {
                const errData = await response.json();
                errorMsg = errData.detail || JSON.stringify(errData);
            } catch (e) { }
            throw new Error(errorMsg);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let fullText = "";
        let buffer = "";

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            let lines = buffer.split('\n\n');
            buffer = lines.pop(); // keep incomplete chunk

            for (let line of lines) {
                if (line.startsWith('data: ')) {
                    const jsonStr = line.replace('data: ', '');
                    try {
                        const data = JSON.parse(jsonStr);
                        if (data.status) {
                            if (data.status === "loading_model") {
                                botContentDiv.innerHTML = `<span class="thinking-pulse"><i class="fa-solid fa-server"></i> <span data-i18n="model_loading">Model Loading (May take a few seconds)...</span></span>`;
                                updateTranslations();
                            } else if (data.status === "generating") {
                                botContentDiv.innerHTML = `<span class="thinking-pulse"><i class="fa-solid fa-circle-notch fa-spin"></i> <span data-i18n="generating">Generating Response...</span></span>`;
                                updateTranslations();
                            }
                        } else if (data.conv_id) {
                            currentConversationId = data.conv_id;
                            // Add to list immediately to avoid null mapping
                            loadConversations();
                        } else if (data.token) {
                            if (fullText === "") { botContentDiv.innerHTML = ""; } // clear status
                            fullText += data.token;

                            let currentContent = fullText;
                            if (currentContent.includes('</think>') && !currentContent.includes('<think>')) {
                                currentContent = '<think>\n' + currentContent;
                            }

                            let formattedText = currentContent
                                .replace(/<think>/g, '<details class="thinking-block" open><summary data-i18n="thinking_process">Thinking Process</summary><div class="thinking-content">')
                                .replace(/<\/think>/g, '</div></details>');

                            botContentDiv.innerHTML = marked.parse(formattedText);
                            updateTranslations();
                            scrollToBottom();
                        } else if (data.done) {
                            // Done.
                        } else if (data.error) {
                            // Escape text for HTML attributes
                            const safeText = text.replace(/'/g, "&apos;").replace(/"/g, "&quot;");
                            const retryHtml = `<br/><br/><button class="retry-btn" data-text="${safeText}" style="background: none; border: 1px solid var(--border-color); color: var(--text-color); padding: 5px 10px; border-radius: 5px; cursor: pointer; font-size: 0.9em;"><i class="fa-solid fa-rotate-right" style="color: var(--danger-color);"></i> Yeniden Dene</button>`;
                            
                            if (fullText === "") {
                                botContentDiv.innerHTML = `<span class="error-text"><i class="fa-solid fa-triangle-exclamation" style="color: var(--danger-color);"></i> [Hata: ${data.error}]</span>` + retryHtml;
                            } else {
                                botContentDiv.innerHTML += `<br/><span class="error-text"><i class="fa-solid fa-triangle-exclamation" style="color: var(--danger-color);"></i> [Hata: ${data.error}]</span>` + retryHtml;
                            }
                        }
                    } catch (e) { }
                }
            }
        }
    } catch (err) {
        // Escape text for HTML attributes
        const safeText = text.replace(/'/g, "&apos;").replace(/"/g, "&quot;");
        const retryHtml = `<br/><br/><button class="retry-btn" data-text="${safeText}" style="background: none; border: 1px solid var(--border-color); color: var(--text-color); padding: 5px 10px; border-radius: 5px; cursor: pointer; font-size: 0.9em;"><i class="fa-solid fa-rotate-right" style="color: var(--danger-color);"></i> Yeniden Dene</button>`;
        
        if (err.name === 'AbortError') {
            botContentDiv.innerHTML += `<br/><span class="error-text"><i class="fa-solid fa-triangle-exclamation" style="color: var(--danger-color);"></i> *[Response Stopped]*</span>` + retryHtml;
        } else {
            let displayError = err.message || "Unknown error";
            if (Array.isArray(displayError)) displayError = JSON.stringify(displayError);
            else if (typeof displayError === 'object') displayError = JSON.stringify(displayError);
            
            if (botContentDiv.innerHTML.includes("fa-circle-notch")) {
                botContentDiv.innerHTML = `<span class="error-text"><i class="fa-solid fa-triangle-exclamation" style="color: var(--danger-color);"></i> Connection lost or error occurred: ${displayError}</span>` + retryHtml;
            } else {
                botContentDiv.innerHTML += `<br/><span class="error-text"><i class="fa-solid fa-triangle-exclamation" style="color: var(--danger-color);"></i> Connection lost or error occurred: ${displayError}</span>` + retryHtml;
            }
        }
    } finally {
        isGenerating = false;
        if (dom.sendBtn) dom.sendBtn.disabled = false;
        if (dom.messageInput) {
            dom.messageInput.disabled = false;
            dom.messageInput.focus();
        }
        if (dom.stopBtn) dom.stopBtn.classList.add('hidden');
        abortController = null;
        loadConversations();

        // Run highlight code on the final rendered HTML
        botContentDiv.querySelectorAll('pre code').forEach((block) => {
            hljs.highlightElement(block);
        });
    }
}
