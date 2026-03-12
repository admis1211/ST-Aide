// 文件上传功能实现

// 初始化上传功能
function initUpload() {
    // 初始化文件上传功能
    const fileUpload = document.getElementById('file-upload');
    
    // 绑定文件选择事件
    fileUpload.addEventListener('change', handleFileSelect);
}

// 处理文件选择
function handleFileSelect(event) {
    // 处理文件选择事件
    const file = event.target.files[0];
    
    if (!file) return;
    
    // 格式校验
    if (!isValidFileType(file)) {
        showErrorModal('仅支持.doc/.docx格式文件');
        return;
    }
    
    // 文件大小校验（10MB）
    const maxSize = 10 * 1024 * 1024;
    if (file.size > maxSize) {
        showErrorModal('文件大小不能超过10MB');
        return;
    }
    
    // 上传文件
    uploadFile(file);
}

// 校验文件类型
function isValidFileType(file) {
    // 校验文件类型是否为Word文档
    // Args:
    //     file: 文件对象
    //     
    // Returns:
    //     bool: True表示有效，False表示无效
    const validExtensions = ['.docx'];
    const fileName = file.name.toLowerCase();
    
    // 检查文件扩展名
    return validExtensions.some(ext => fileName.endsWith(ext));
}

// 上传文件
async function uploadFile(file) {
    // 上传文件到后端
    const formData = new FormData();
    formData.append('file', file);
    
    // 显示上传进度
    showUploadProgress();
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData,
            headers: {
                // 注意：不要设置Content-Type，浏览器会自动设置并添加boundary
            },
            // 添加进度监听
            onUploadProgress: (progressEvent) => {
                updateUploadProgress(progressEvent.loaded, progressEvent.total);
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            // 上传成功，解析文档
            await parseDocument(data.file_id);
        } else {
            // 上传失败
            showErrorModal(data.error || '文件上传失败');
        }
    } catch (error) {
        // 网络错误
        showErrorModal(`文件上传失败：${error.message}`);
    } finally {
        // 隐藏上传进度
        hideUploadProgress();
        
        // 重置文件输入
        document.getElementById('file-upload').value = '';
    }
}

// 解析文档
async function parseDocument(fileId) {
    // 解析上传的文档
    // Args:
    //     fileId: 文件ID
    try {
        // 显示加载动画
        showLoading();
        
        const response = await fetch('/api/parse-doc', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                file_id: fileId,
                extract_type: 'full'
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            // 解析成功，关联文档到对话
            setCurrentDocId(fileId);
        } else {
            // 解析失败
            showErrorModal(data.error || '文档解析失败');
        }
    } catch (error) {
        // 网络错误
        showErrorModal(`文档解析失败：${error.message}`);
    } finally {
        // 隐藏加载动画
        hideLoading();
    }
}

// 显示上传进度
function showUploadProgress() {
    // 显示上传进度条
    const uploadProgress = document.getElementById('upload-progress');
    uploadProgress.classList.add('visible');
    
    // 重置进度
    updateUploadProgress(0, 1);
}

// 更新上传进度
function updateUploadProgress(loaded, total) {
    // 更新上传进度条
    // Args:
    //     loaded: 已上传字节数
    //     total: 总字节数
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    
    const percentage = total > 0 ? Math.round((loaded / total) * 100) : 0;
    
    progressFill.style.width = `${percentage}%`;
    progressText.textContent = `${percentage}%`;
}

// 隐藏上传进度
function hideUploadProgress() {
    // 隐藏上传进度条
    const uploadProgress = document.getElementById('upload-progress');
    
    // 延迟隐藏，让用户看到100%的状态
    setTimeout(() => {
        uploadProgress.classList.remove('visible');
    }, 500);
}

// 显示错误模态框
function showErrorModal(message) {
    // 显示错误模态框
    // Args:
    //     message: 错误信息
    const errorModal = document.getElementById('error-modal');
    const errorMessage = document.getElementById('error-message');
    const errorClose = document.getElementById('error-close');
    
    errorMessage.textContent = message;
    errorModal.style.display = 'flex';
    
    // 绑定关闭事件
    errorClose.onclick = () => {
        errorModal.style.display = 'none';
    };
    
    // 点击模态框外部关闭
    errorModal.onclick = (event) => {
        if (event.target === errorModal) {
            errorModal.style.display = 'none';
        }
    };
    
    // ESC键关闭
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            errorModal.style.display = 'none';
        }
    });
}

// 显示加载动画
function showLoading() {
    // 显示加载动画
    const loading = document.getElementById('loading');
    loading.style.display = 'flex';
}

// 隐藏加载动画
function hideLoading() {
    // 隐藏加载动画
    const loading = document.getElementById('loading');
    loading.style.display = 'none';
}
