// CSV转Excel功能实现
function initCsvToExcel() {
    const csvToExcelBtn = document.getElementById('csv-to-excel-btn');
    // 新增：标记按钮是否处于“等待选择”状态，避免重复调用
    let isProcessing = false;

    // 绑定点击事件，增加状态判断
    csvToExcelBtn.addEventListener('click', async () => {
        // 若正在处理中，阻止重复点击
        if (isProcessing) return;
        await handleCsvToExcelClick();
    });

    // 处理CSV转Excel按钮点击（核心逻辑）
    async function handleCsvToExcelClick() {
        try {
            isProcessing = true; // 标记为“处理中”
            csvToExcelBtn.disabled = true; // 禁用按钮，避免重复触发
            showLoading();

            // 1. 调用后端API选择CSV文件（增加超时处理：15秒未选择则超时）
            const selectResponse = await Promise.race([
                fetch('/api/csv-to-excel/select-file', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({})
                }),
                // 超时控制
                new Promise((_, reject) =>
                    setTimeout(() => reject(new Error('文件选择超时，请重试')), 15000)
                )
            ]);

            // 检查接口响应状态（新增：处理404/500等HTTP错误）
            if (!selectResponse.ok) {
                throw new Error(`文件选择接口异常：${selectResponse.statusText}`);
            }

            const selectData = await selectResponse.json();
            // 关键修复：明确判断“用户取消选择”与“接口失败”的区别
            if (!selectData.success) {
                // 若错误信息为“用户取消”，不弹出错误提示，仅重置状态
                if (selectData.error.includes('用户取消')) {
                    return;
                }
                throw new Error(selectData.error || '未选择CSV文件');
            }

            const csvPath = selectData.file_path;
            if (!csvPath || csvPath.trim() === '') {
                throw new Error('未获取到CSV文件路径');
            }

            // 2. 提取文件名，触发保存弹窗（确保仅在CSV选择成功后调用）
            const csvFileName = csvPath.split('\\').pop().split('/').pop();
            const defaultSaveName = csvFileName.replace('.csv', '');
            
            // 调用保存接口（同样增加超时处理）
            const saveResponse = await Promise.race([
                fetch('/api/csv-to-excel/save-file', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ default_name: defaultSaveName })
                }),
                new Promise((_, reject) =>
                    setTimeout(() => reject(new Error('保存路径选择超时，请重试')), 15000)
                )
            ]);

            if (!saveResponse.ok) {
                throw new Error(`保存路径接口异常：${saveResponse.statusText}`);
            }

            const saveData = await saveResponse.json();
            if (!saveData.success) {
                if (saveData.error.includes('用户取消')) {
                    return;
                }
                throw new Error(saveData.error || '未选择保存路径');
            }

            const savePath = saveData.save_path;
            if (!savePath || savePath.trim() === '') {
                throw new Error('未获取到Excel保存路径');
            }

            // 3. 调用转换接口（此处逻辑不变，仅确保前两步成功后执行）
            const convertResponse = await fetch('/api/csv-to-excel/convert', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    csv_path: csvPath,
                    save_path: savePath
                })
            });

            const convertData = await convertResponse.json();
            if (!convertData.success) {
                throw new Error(convertData.error || '转换失败');
            }

            showCopyToast('转换成功');

        } catch (error) {
            // 仅在非“用户取消”场景下显示错误提示
            if (!error.message.includes('用户取消') && !error.message.includes('超时')) {
                showErrorModal(error.message);
            }
        } finally {
            // 关键修复：无论成功/失败/取消，都重置状态
            hideLoading();
            isProcessing = false; // 解除“处理中”标记
            csvToExcelBtn.disabled = false; // 重新启用按钮
        }
    }

    // 导出函数
    window.initCsvToExcel = initCsvToExcel;
}