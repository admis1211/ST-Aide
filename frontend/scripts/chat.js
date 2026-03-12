// 对话功能实现

// 全局变量
let conversationId = generateConversationId();
let currentDocId = null;

// 生成会话ID
function generateConversationId() {
    // 生成唯一的会话ID
    return `conv_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

// 初始化对话功能
function initChat() {
    // 初始化对话功能
    const messageInput = document.getElementById('message-input');
    const sendBtn = document.getElementById('send-btn');
    const clearBtn = document.getElementById('clear-btn');
    
    // 绑定事件
    messageInput.addEventListener('keydown', handleKeyDown);
    sendBtn.addEventListener('click', sendMessage);
    clearBtn.addEventListener('click', clearChat);
    
    // 自动调整输入框高度
    messageInput.addEventListener('input', autoResizeTextarea);
    
    // 加载历史对话
    loadHistory();
}

// 处理键盘事件
function handleKeyDown(event) {
    // 处理键盘事件，回车发送消息
    // 回车发送，Shift+回车换行
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

// 自动调整输入框高度
function autoResizeTextarea() {
    // 自动调整输入框高度
    const textarea = document.getElementById('message-input');
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
}

// 发送消息
async function sendMessage() {
    // 发送消息到后端
    const messageInput = document.getElementById('message-input');
    const message = messageInput.value.trim();
    
    if (!message) return;
    
    // 显示加载动画
    showLoading();
    
    // 清空输入框
    messageInput.value = '';
    autoResizeTextarea();
    
    // 添加用户消息到对话历史
    addMessageToHistory('user', message);
    
    try {
        // 添加AI消息容器，用于实时更新
        const aiMessageElement = addMessageToHistory('assistant', '', true);
        const contentDiv = aiMessageElement.querySelector('.message-content');
        
        // 调用后端流式API
        const response = await fetch('/api/chat/stream', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                conversation_id: conversationId,
                message: message,
                doc_id: currentDocId
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'API调用失败');
        }
        
        // 处理流式响应
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let fullResponse = '';
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            
            // 处理每一行数据
            let newlineIndex;
            while ((newlineIndex = buffer.indexOf('\n')) !== -1) {
                const line = buffer.slice(0, newlineIndex).trim();
                buffer = buffer.slice(newlineIndex + 1);
                
                if (line.startsWith('data: ')) {
                    const data = line.slice(6);
                    if (data) {
                        try {
                            const chunk = JSON.parse(data);
                            if (chunk.chunk) {
                                fullResponse += chunk.chunk;
                                // 实时更新AI消息内容，实现打字机效果
                                contentDiv.innerHTML = renderMarkdown(fullResponse) + '<button class="copy-btn" style="display: none;">复制</button>';
                                scrollToBottom();
                            }
                            
                            if (chunk.done) {
                                // 完成后添加复制按钮
                                const copyBtn = contentDiv.querySelector('.copy-btn');
                                copyBtn.style.display = 'inline-block';
                                copyBtn.innerHTML = '复制';
                                copyBtn.addEventListener('click', () => copyToClipboard(fullResponse));
                                break;
                            }
                            
                            if (chunk.error) {
                                throw new Error(chunk.error);
                            }
                        } catch (e) {
                            console.error('解析流式响应失败:', e);
                        }
                    }
                }
            }
        }
        
    } catch (error) {
        // 显示网络错误
        addMessageToHistory('assistant', `网络错误：${error.message}`);
    } finally {
        // 隐藏加载动画
        hideLoading();
    }
}

// 显示加载动画
function showLoading() {
    // 显示加载动画
    const loading = document.getElementById('loading');
    loading.style.display = 'flex';
    
    // 为发送按钮添加思考状态
    const sendBtn = document.getElementById('send-btn');
    sendBtn.classList.add('thinking');
}

// 隐藏加载动画
function hideLoading() {
    // 隐藏加载动画
    const loading = document.getElementById('loading');
    loading.style.display = 'none';
    
    // 移除发送按钮的思考状态
    const sendBtn = document.getElementById('send-btn');
    sendBtn.classList.remove('thinking');
}

// 添加消息到对话历史
function addMessageToHistory(role, content, isStream = false) {
    // 添加消息到对话历史
    // Args:
    //     role: 角色，'user'或'assistant'
    //     content: 消息内容
    //     isStream: 是否为流式消息，用于实时更新
    const chatHistory = document.getElementById('chat-history');
    
    // 创建消息元素
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    
    // 创建消息内容
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    // 渲染Markdown
    contentDiv.innerHTML = renderMarkdown(content);
    
    // 如果是AI消息，添加复制按钮
    if (role === 'assistant' && !isStream) {
        const copyBtn = document.createElement('button');
        copyBtn.className = 'copy-btn';
        copyBtn.innerHTML = '复制';
        copyBtn.addEventListener('click', () => copyToClipboard(content));
        contentDiv.appendChild(copyBtn);
    }
    
    messageDiv.appendChild(contentDiv);
    chatHistory.appendChild(messageDiv);
    
    // 滚动到底部
    scrollToBottom();
    
    // 返回消息元素，用于流式更新
    return messageDiv;
}

// 渲染Markdown
function renderMarkdown(text) {
    // 简单的Markdown渲染
    // Args:
    //     text: Markdown文本
    //     
    // Returns:
    //     string: HTML文本
    
    // 处理换行符
    text = text.replace(/\r\n/g, '\n');
    
    // 粗体
    text = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // 斜体
    text = text.replace(/\*(.*?)\*/g, '<em>$1</em>');
    
    // 代码块（支持语言标识）
    text = text.replace(/```(\w+)?\s*([\s\S]*?)```/g, function(match, lang, code) {
        // 生成唯一ID
        const codeId = `code-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
        
        // 语言标识，默认为空
        const language = lang || '';
        
        // 清理代码内容
        const codeContent = code.trim();
        
        // 生成代码块容器，带有复制和下载按钮
        return `<div class="code-container">
            <div class="code-header">
                <span class="code-lang">${language}</span>
                <div class="code-actions">
                    <button class="code-copy-btn" onclick="copyToClipboard(document.getElementById('${codeId}').textContent)">
                        复制
                    </button>
                    <button class="code-download-btn" onclick="downloadCode('${codeId}', '${language}')">
                        下载
                    </button>
                </div>
            </div>
            <pre><code id="${codeId}">${codeContent}</code></pre>
        </div>`;
    });
    
    // 行内代码
    text = text.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // 标题
    text = text.replace(/^### (.*$)/gm, '<h3>$1</h3>');
    text = text.replace(/^## (.*$)/gm, '<h2>$1</h2>');
    text = text.replace(/^# (.*$)/gm, '<h1>$1</h1>');
    
    // 引用
    text = text.replace(/^> (.*$)/gm, '<blockquote>$1</blockquote>');
    
    // 链接
    text = text.replace(/\[(.*?)\]\((.*?)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    
    // 处理Markdown表格
    text = text.replace(/(^\|.*\|\n)+/gm, function(tableMatch) {
        // 清理表格内容
        const tableContent = tableMatch.trim();
        const lines = tableContent.split('\n');
        
        // 生成表格HTML
        let tableHtml = '<table class="markdown-table">';
        let isHeader = true;
        
        for (let i = 0; i < lines.length; i++) {
            const line = lines[i].trim();
            if (!line) continue;
            
            // 跳过分隔线
            if (line.match(/^\|[-:| ]+\|$/)) {
                isHeader = false;
                continue;
            }
            
            // 解析行
            const columns = line.split('|').slice(1, -1).map(col => col.trim());
            
            // 生成行HTML
            if (isHeader) {
                tableHtml += '<thead><tr>';
                columns.forEach(col => {
                    tableHtml += `<th>${col}</th>`;
                });
                tableHtml += '</tr></thead>';
            } else {
                tableHtml += '<tr>';
                columns.forEach(col => {
                    tableHtml += `<td>${col}</td>`;
                });
                tableHtml += '</tr>';
            }
        }
        
        tableHtml += '</table>';
        return tableHtml;
    });
    
    // 处理无序列表
    // 先将连续的无序列表项合并
    text = text.replace(/(?:^- (.*$)\n?)+/gm, function(match) {
        const items = match.match(/^- (.*$)/gm).map(item => {
            const content = item.slice(2).trim();
            return `<li>${content}</li>`;
        }).join('');
        return `<ul>${items}</ul>`;
    });
    
    // 处理有序列表
    // 先将连续的有序列表项合并
    text = text.replace(/(?:^\d+\. (.*$)\n?)+/gm, function(match) {
        const items = match.match(/^\d+\. (.*$)/gm).map(item => {
            const content = item.replace(/^\d+\. /, '').trim();
            return `<li>${content}</li>`;
        }).join('');
        return `<ol>${items}</ol>`;
    });
    
    // 处理分隔线
    text = text.replace(/^---$/gm, '<hr>');
    
    // 处理段落
    // 先将文本按空行分割成段落
    const paragraphs = text.split(/\n\s*\n/);
    
    // 对每个段落进行处理
    const processedParagraphs = paragraphs.map(paragraph => {
        // 如果段落已经是HTML标签，则直接返回
        if (/^<(h[1-6]|pre|ul|ol|blockquote|hr|table)/.test(paragraph.trim())) {
            return paragraph;
        }
        // 否则，包装成段落标签
        return `<p>${paragraph.trim()}</p>`;
    });
    
    // 重新组合成完整的HTML
    return processedParagraphs.join('\n\n');
}

// 复制到剪贴板
async function copyToClipboard(text) {
    // 复制文本到剪贴板
    // Args:
    //     text: 要复制的文本
    try {
        await navigator.clipboard.writeText(text);
        showCopyToast();
    } catch (error) {
        // 降级方案
        const textarea = document.createElement('textarea');
        textarea.value = text;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        showCopyToast();
    }
}

// 复制表格Markdown
async function copyTableMarkdown(tableId, markdownText) {
    // 复制表格的Markdown文本
    // Args:
    //     tableId: 表格ID
    //     markdownText: 表格的Markdown文本
    await copyToClipboard(markdownText);
}

// 下载代码内容
function downloadCode(codeId, language) {
    // 下载代码内容为文件
    // Args:
    //     codeId: 代码元素ID
    //     language: 代码语言
    
    const codeElement = document.getElementById(codeId);
    if (!codeElement) return;
    
    const codeContent = codeElement.textContent;
    
    // 根据语言设置文件扩展名和MIME类型
    let extension, mimeType;
    switch (language.toLowerCase()) {
        case 'csv':
            extension = 'csv';
            mimeType = 'text/csv;charset=utf-8';
            break;
        case 'json':
            extension = 'json';
            mimeType = 'application/json;charset=utf-8';
            break;
        case 'js':
        case 'javascript':
            extension = 'js';
            mimeType = 'text/javascript;charset=utf-8';
            break;
        case 'python':
        case 'py':
            extension = 'py';
            mimeType = 'text/x-python;charset=utf-8';
            break;
        case 'html':
            extension = 'html';
            mimeType = 'text/html;charset=utf-8';
            break;
        case 'css':
            extension = 'css';
            mimeType = 'text/css;charset=utf-8';
            break;
        default:
            extension = 'txt';
            mimeType = 'text/plain;charset=utf-8';
    }
    
    // 创建Blob对象
    const blob = new Blob([codeContent], { type: mimeType });
    
    // 创建下载链接
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `${language}_code_${Date.now()}.${extension}`;
    
    // 触发下载
    document.body.appendChild(link);
    link.click();
    
    // 清理
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
    
    // 显示下载成功提示
    showCopyToast();
}

// 显示复制成功提示
function showCopyToast() {
    // 显示复制成功提示
    const toast = document.getElementById('copy-toast');
    toast.style.display = 'block';
    
    // 2秒后自动隐藏
    setTimeout(() => {
        toast.style.display = 'none';
    }, 2000);
}

// 滚动到底部
function scrollToBottom() {
    // 智能滚动：只有当用户接近底部时才自动滚动
    const chatHistory = document.getElementById('chat-history');
    const scrollThreshold = 200; // 底部阈值，像素
    
    // 计算当前滚动位置与底部的距离
    const distanceToBottom = chatHistory.scrollHeight - chatHistory.scrollTop - chatHistory.clientHeight;
    
    // 如果用户接近底部，则自动滚动到底部
    if (distanceToBottom < scrollThreshold) {
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }
}

// 加载历史对话
async function loadHistory() {
    // 加载历史对话
    try {
        const response = await fetch(`/api/history?conversation_id=${conversationId}`);
        const data = await response.json();
        
        if (data.success && data.history) {
            const chatHistory = document.getElementById('chat-history');
            chatHistory.innerHTML = '';
            
            // 添加历史消息
            data.history.forEach(msg => {
                addMessageToHistory(msg.role, msg.content);
            });
            
            // 如果没有历史消息，添加初始系统提示
            if (data.history.length === 0) {
                const systemPrompt = "我是 ST Aide，专为软件测试工程师提供支持。我的核心功能是分析各类接口文档（如 Swagger、OpenAPI 等），协助工程师高效编写测试用例，并生成符合接口规范的 JSON 格式内容，且确保输出内容适配 apifox 工具的使用场景，便于直接在 apifox 中调用或导入使用。我会基于接口文档中的路径、请求方法、参数（含类型、约束、示例）、响应结构等信息，提供精准、规范的分析结果与输出内容。";
                addMessageToHistory('assistant', systemPrompt);
            }
        }
    } catch (error) {
        console.error('加载历史对话失败:', error);
    }
}

// 清空对话
async function clearChat() {
    // 清空对话历史
    try {
        const response = await fetch(`/api/history?conversation_id=${conversationId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            // 清空对话历史
            const chatHistory = document.getElementById('chat-history');
            chatHistory.innerHTML = '';
            
            // 重置会话ID
            conversationId = generateConversationId();
            
            // 重置文档ID
            setCurrentDocId(null);
        }
    } catch (error) {
        console.error('清空对话失败:', error);
    }
}



// 设置当前文档ID
function setCurrentDocId(docId) {
    // 设置当前关联的文档ID
    // Args:
    //     docId: 文档ID，null表示无文档
    currentDocId = docId;
    
    const docLoaded = document.getElementById('doc-loaded');
    if (docId) {
        docLoaded.style.display = 'flex';
    } else {
        docLoaded.style.display = 'none';
    }
}

// 获取当前文档ID
function getCurrentDocId() {
    // 获取当前关联的文档ID
    // Returns:
    //     number|null: 当前文档ID
    return currentDocId;
}

// 导出函数（供其他模块使用）
window.setCurrentDocId = setCurrentDocId;
window.getCurrentDocId = getCurrentDocId;
