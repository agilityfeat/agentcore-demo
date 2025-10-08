const API_URL = '/api/chat';
let sessionId = generateSessionId();

function generateSessionId() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

function addMessage(content, isUser, timing = null) {
    const messagesDiv = document.getElementById('messages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user' : 'agent'}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    // Handle different content types
    if (typeof content === 'string') {
        contentDiv.textContent = content;
    } else {
        contentDiv.textContent = JSON.stringify(content, null, 2);
    }
    
    messageDiv.appendChild(contentDiv);
    
    if (timing) {
        const timingDiv = document.createElement('div');
        timingDiv.className = 'message-timing';
        timingDiv.textContent = `⏱️ ${timing.toFixed(2)}s`;
        messageDiv.appendChild(timingDiv);
    }
    
    messagesDiv.appendChild(messageDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function showTypingIndicator() {
    const messagesDiv = document.getElementById('messages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message agent';
    typingDiv.id = 'typing-indicator';
    
    const indicator = document.createElement('div');
    indicator.className = 'typing-indicator';
    indicator.innerHTML = '<span></span><span></span><span></span>';
    
    typingDiv.appendChild(indicator);
    messagesDiv.appendChild(typingDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) indicator.remove();
}

function setStatus(message) {
    document.getElementById('status').textContent = message;
}

async function sendMessage() {
    const input = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const message = input.value.trim();
    
    if (!message) return;
    
    addMessage(message, true);
    input.value = '';
    sendBtn.disabled = true;
    showTypingIndicator();
    setStatus('Thinking...');
    
    const startTime = performance.now();
    
    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: message, session_id: sessionId })
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        const endTime = performance.now();
        const timing = (endTime - startTime) / 1000;
        
        removeTypingIndicator();
        
        // Extract text from result (handle string or object)
        let resultText = data.result;
        if (typeof resultText === 'object') {
            resultText = resultText.content?.[0]?.text || JSON.stringify(resultText, null, 2);
        }
        
        addMessage(resultText, false, timing);
        setStatus('Ready');
    } catch (error) {
        removeTypingIndicator();
        addMessage('Sorry, there was an error processing your request.', false);
        setStatus(`Error: ${error.message}`);
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
}

document.getElementById('send-btn').addEventListener('click', sendMessage);
document.getElementById('user-input').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

document.getElementById('session-info').textContent = `Session: ${sessionId.substring(0, 8)}...`;
setStatus('Ready');
