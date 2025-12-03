// Global variables
let currentConfig = null;
let originalConfig = null;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    initializeUpload();
    initializeEditor();
});

// Upload functionality
function initializeUpload() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    
    // Click to upload
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });
    
    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFile(e.target.files[0]);
        }
    });
    
    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        
        if (e.dataTransfer.files.length > 0) {
            const file = e.dataTransfer.files[0];
            if (file.name.endsWith('.mobileconfig')) {
                handleFile(file);
            } else {
                showAlert('Vui lòng chọn file .mobileconfig', 'error');
            }
        }
    });
}

function handleFile(file) {
    if (!file.name.endsWith('.mobileconfig')) {
        showAlert('File phải có định dạng .mobileconfig', 'error');
        return;
    }
    
    showLoading(true);
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch('/api/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        // Kiểm tra content-type trước khi parse JSON
        const contentType = response.headers.get('content-type');
        if (!contentType || !contentType.includes('application/json')) {
            return response.text().then(text => {
                throw new Error('Server trả về dữ liệu không phải JSON. Response: ' + text.substring(0, 200));
            });
        }
        return response.json();
    })
    .then(data => {
        showLoading(false);
        
        if (data.success) {
            currentConfig = data.config;
            originalConfig = JSON.parse(JSON.stringify(data.config));
            
            // Update UI
            document.getElementById('fileName').textContent = data.filename;
            document.getElementById('fileInfo').style.display = 'block';
            
            // Hiển thị thông tin file
            if (data.file_info) {
                let fileInfoText = data.filename;
                if (data.file_info.original_size) {
                    const sizeKB = (data.file_info.original_size / 1024).toFixed(2);
                    fileInfoText += ` (${sizeKB} KB`;
                    if (data.file_info.is_signed) {
                        fileInfoText += ', đã ký số';
                    }
                    fileInfoText += ')';
                }
                document.getElementById('fileName').textContent = fileInfoText;
                
                // Hiển thị thông tin chữ ký nếu có
                if (data.file_info.is_signed) {
                    displaySignatureInfo(data.file_info);
                    document.getElementById('signatureSection').style.display = 'block';
                    showAlert('File gốc đã được ký số. File sau khi lưu sẽ không còn chữ ký và sẽ nhỏ hơn file gốc.', 'warning');
                } else {
                    document.getElementById('signatureSection').style.display = 'none';
                }
            }
            
            document.getElementById('uploadSection').style.display = 'none';
            document.getElementById('editorSection').style.display = 'block';
            document.getElementById('downloadSection').style.display = 'none';
            
            // Load config into editor
            loadConfigIntoEditor(data.config);
            loadFormEditor(data.config);
            
            showAlert('File đã được tải lên thành công!', 'success');
        } else {
            showAlert(data.error || 'Lỗi khi tải file lên', 'error');
        }
    })
    .catch(error => {
        showLoading(false);
        console.error('Upload error:', error);
        showAlert('Lỗi khi tải file lên: ' + error.message, 'error');
    });
}

// Editor functionality
function initializeEditor() {
    const editor = document.getElementById('jsonEditorTextarea');
    
    if (editor) {
        editor.addEventListener('input', () => {
            updateEditorStatus();
            syncFormFromJSON();
        });
        
        editor.addEventListener('keydown', (e) => {
            // Tab support
            if (e.key === 'Tab') {
                e.preventDefault();
                const start = editor.selectionStart;
                const end = editor.selectionEnd;
                editor.value = editor.value.substring(0, start) + '  ' + editor.value.substring(end);
                editor.selectionStart = editor.selectionEnd = start + 2;
            }
            
            // Ctrl+S to save
            if (e.ctrlKey && e.key === 's') {
                e.preventDefault();
                saveFile();
            }
        });
    }
}

function switchEditorMode(mode) {
    const formEditor = document.getElementById('formEditor');
    const jsonEditor = document.getElementById('jsonEditor');
    const formTabBtn = document.getElementById('formTabBtn');
    const jsonTabBtn = document.getElementById('jsonTabBtn');
    
    if (mode === 'form') {
        formEditor.style.display = 'block';
        jsonEditor.style.display = 'none';
        formTabBtn.classList.add('active');
        jsonTabBtn.classList.remove('active');
    } else {
        formEditor.style.display = 'none';
        jsonEditor.style.display = 'block';
        formTabBtn.classList.remove('active');
        jsonTabBtn.classList.add('active');
        // Sync JSON from form when switching
        syncJSONFromForm();
    }
}

function loadConfigIntoEditor(config) {
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    try {
        const jsonString = JSON.stringify(config, null, 2);
        editor.value = jsonString;
        updateEditorStatus();
    } catch (error) {
        showAlert('Lỗi khi load config vào editor: ' + error.message, 'error');
    }
}

function loadFormEditor(config) {
    if (!config) return;
    
    // Load basic info
    document.getElementById('formPayloadDisplayName').value = config.PayloadDisplayName || '';
    document.getElementById('formPayloadDescription').value = config.PayloadDescription || '';
    document.getElementById('formPayloadIdentifier').value = config.PayloadIdentifier || '';
    document.getElementById('formPayloadOrganization').value = config.PayloadOrganization || '';
    document.getElementById('formPayloadVersion').value = config.PayloadVersion || 1;
    document.getElementById('formPayloadUUID').value = config.PayloadUUID || '';
    
    // Load expiration date
    const expirationDateInput = document.getElementById('formPayloadExpirationDate');
    if (config.PayloadExpirationDate) {
        // Handle different date formats
        let dateValue = config.PayloadExpirationDate;
        
        // If it's a string, try to parse it
        if (typeof dateValue === 'string') {
            // Try ISO 8601 format
            try {
                const date = new Date(dateValue);
                if (!isNaN(date.getTime())) {
                    // Convert to datetime-local format (YYYY-MM-DDTHH:mm)
                    const year = date.getFullYear();
                    const month = String(date.getMonth() + 1).padStart(2, '0');
                    const day = String(date.getDate()).padStart(2, '0');
                    const hours = String(date.getHours()).padStart(2, '0');
                    const minutes = String(date.getMinutes()).padStart(2, '0');
                    expirationDateInput.value = `${year}-${month}-${day}T${hours}:${minutes}`;
                }
            } catch (e) {
                console.error('Error parsing expiration date:', e);
                expirationDateInput.value = '';
            }
        } else {
            expirationDateInput.value = '';
        }
    } else {
        expirationDateInput.value = '';
    }
    
    // Load removal date
    const removalDateInput = document.getElementById('formPayloadRemovalDate');
    if (config.PayloadRemovalDate) {
        let dateValue = config.PayloadRemovalDate;
        
        if (typeof dateValue === 'string') {
            try {
                const date = new Date(dateValue);
                if (!isNaN(date.getTime())) {
                    const year = date.getFullYear();
                    const month = String(date.getMonth() + 1).padStart(2, '0');
                    const day = String(date.getDate()).padStart(2, '0');
                    const hours = String(date.getHours()).padStart(2, '0');
                    const minutes = String(date.getMinutes()).padStart(2, '0');
                    removalDateInput.value = `${year}-${month}-${day}T${hours}:${minutes}`;
                }
            } catch (e) {
                console.error('Error parsing removal date:', e);
                removalDateInput.value = '';
            }
        } else {
            removalDateInput.value = '';
        }
    } else {
        removalDateInput.value = '';
    }
    
    // Load payloads
    renderPayloads(config.PayloadContent || []);
}

function renderPayloads(payloads) {
    const container = document.getElementById('payloadsList');
    container.innerHTML = '';
    
    if (!payloads || payloads.length === 0) {
        container.innerHTML = '<p style="color: var(--text-secondary);">Không có payload nào</p>';
        return;
    }
    
    payloads.forEach((payload, index) => {
        const payloadDiv = document.createElement('div');
        payloadDiv.className = 'payload-item';
        payloadDiv.innerHTML = `
            <div class="payload-header">
                <h4>Payload ${index + 1}: ${payload.PayloadDisplayName || payload.PayloadType || 'Unknown'}</h4>
            </div>
            <div class="form-grid">
                <div class="form-group">
                    <label>Loại Payload (PayloadType)</label>
                    <input type="text" class="form-input" value="${payload.PayloadType || ''}" 
                           onchange="updatePayloadField(${index}, 'PayloadType', this.value)">
                </div>
                <div class="form-group">
                    <label>Tên hiển thị (PayloadDisplayName)</label>
                    <input type="text" class="form-input" value="${payload.PayloadDisplayName || ''}" 
                           onchange="updatePayloadField(${index}, 'PayloadDisplayName', this.value)">
                </div>
                <div class="form-group">
                    <label>Payload Identifier</label>
                    <input type="text" class="form-input" value="${payload.PayloadIdentifier || ''}" 
                           onchange="updatePayloadField(${index}, 'PayloadIdentifier', this.value)">
                </div>
                <div class="form-group">
                    <label>Payload UUID</label>
                    <div class="input-with-button">
                        <input type="text" class="form-input" value="${payload.PayloadUUID || ''}" 
                               onchange="updatePayloadField(${index}, 'PayloadUUID', this.value)">
                        <button class="btn btn-sm btn-outline" onclick="generatePayloadUUID(${index})" title="Tạo UUID mới">
                            <i class="fas fa-key"></i>
                        </button>
                    </div>
                </div>
            </div>
            ${renderDNSSettings(payload, index)}
        `;
        container.appendChild(payloadDiv);
    });
}

function renderDNSSettings(payload, payloadIndex) {
    if (!payload.DNSSettings) return '';
    
    const dns = payload.DNSSettings;
    const domains = dns.SupplementalMatchDomains || [];
    
    let domainsHTML = domains.map((domain, idx) => `
        <div class="domain-item">
            <input type="text" class="form-input" value="${domain}" 
                   onchange="updateDomain(${payloadIndex}, ${idx}, this.value)">
            <button class="btn btn-sm btn-danger" onclick="removeDomain(${payloadIndex}, ${idx})">
                <i class="fas fa-trash"></i>
            </button>
        </div>
    `).join('');
    
    return `
        <div class="dns-settings">
            <h4><i class="fas fa-network-wired"></i> DNS Settings</h4>
            <div class="form-grid">
                <div class="form-group">
                    <label>DNS Protocol</label>
                    <input type="text" class="form-input" value="${dns.DNSProtocol || ''}" 
                           onchange="updateDNSField(${payloadIndex}, 'DNSProtocol', this.value)">
                </div>
                <div class="form-group">
                    <label>Server URL</label>
                    <input type="text" class="form-input" value="${dns.ServerURL || ''}" 
                           onchange="updateDNSField(${payloadIndex}, 'ServerURL', this.value)">
                </div>
            </div>
            <div class="domains-list">
                <label><strong>Domains:</strong></label>
                <div id="domains-${payloadIndex}">
                    ${domainsHTML}
                </div>
                <button class="btn btn-sm btn-outline add-domain-btn" onclick="addDomain(${payloadIndex})">
                    <i class="fas fa-plus"></i> Thêm Domain
                </button>
            </div>
        </div>
    `;
}

function updateConfigFromForm() {
    if (!currentConfig) return;
    
    currentConfig.PayloadDisplayName = document.getElementById('formPayloadDisplayName').value;
    currentConfig.PayloadDescription = document.getElementById('formPayloadDescription').value;
    currentConfig.PayloadIdentifier = document.getElementById('formPayloadIdentifier').value;
    currentConfig.PayloadOrganization = document.getElementById('formPayloadOrganization').value;
    currentConfig.PayloadVersion = parseInt(document.getElementById('formPayloadVersion').value) || 1;
    currentConfig.PayloadUUID = document.getElementById('formPayloadUUID').value;
    
    // Handle expiration date
    const expirationDateInput = document.getElementById('formPayloadExpirationDate');
    if (expirationDateInput && expirationDateInput.value) {
        // Convert datetime-local to ISO 8601 format
        const date = new Date(expirationDateInput.value);
        if (!isNaN(date.getTime())) {
            // Format as ISO 8601 string
            currentConfig.PayloadExpirationDate = date.toISOString();
        }
    } else {
        // Remove expiration date if empty
        if (currentConfig.PayloadExpirationDate) {
            delete currentConfig.PayloadExpirationDate;
        }
    }
    
    // Handle removal date
    const removalDateInput = document.getElementById('formPayloadRemovalDate');
    if (removalDateInput && removalDateInput.value) {
        const date = new Date(removalDateInput.value);
        if (!isNaN(date.getTime())) {
            currentConfig.PayloadRemovalDate = date.toISOString();
        }
    } else {
        // Remove removal date if empty
        if (currentConfig.PayloadRemovalDate) {
            delete currentConfig.PayloadRemovalDate;
        }
    }
    
    // Sync to JSON editor
    syncJSONFromForm();
}

function clearExpirationDate() {
    const expirationDateInput = document.getElementById('formPayloadExpirationDate');
    if (expirationDateInput) {
        expirationDateInput.value = '';
        updateConfigFromForm();
        showAlert('Đã xóa hạn sử dụng', 'info');
    }
}

function clearRemovalDate() {
    const removalDateInput = document.getElementById('formPayloadRemovalDate');
    if (removalDateInput) {
        removalDateInput.value = '';
        updateConfigFromForm();
        showAlert('Đã xóa ngày tự động xóa', 'info');
    }
}

function displaySignatureInfo(fileInfo) {
    const signatureSection = document.getElementById('signatureInfo');
    if (!signatureSection) return;
    
    const payloadKB = ((fileInfo.payload_size || 0) / 1024).toFixed(2);
    const signatureKB = ((fileInfo.signature_size || 0) / 1024).toFixed(2);
    const totalKB = ((fileInfo.original_size || 0) / 1024).toFixed(2);
    
    signatureSection.innerHTML = `
        <div class="signature-details">
            <div class="signature-item">
                <strong>Trạng thái:</strong> 
                <span style="color: #34C759;">
                    <i class="fas fa-check-circle"></i> Đã ký số (CMS Signed)
                </span>
            </div>
            <div class="signature-item">
                <strong>Kích thước file gốc:</strong> ${totalKB} KB
            </div>
            <div class="signature-item">
                <strong>Kích thước payload:</strong> ${payloadKB} KB
            </div>
            <div class="signature-item">
                <strong>Kích thước chữ ký:</strong> ${signatureKB} KB
                <small style="color: var(--text-secondary); margin-left: 10px;">
                    (Bao gồm CMS signature và certificate)
                </small>
            </div>
            <div class="signature-item" style="margin-top: 15px;">
                <strong>Định dạng:</strong> 
                ${fileInfo.has_cms ? 'CMS (Cryptographic Message Syntax)' : 'Không xác định'}
            </div>
        </div>
    `;
}

function updatePayloadField(payloadIndex, field, value) {
    if (!currentConfig || !currentConfig.PayloadContent) return;
    
    currentConfig.PayloadContent[payloadIndex][field] = value;
    syncJSONFromForm();
}

function updateDNSField(payloadIndex, field, value) {
    if (!currentConfig || !currentConfig.PayloadContent) return;
    
    if (!currentConfig.PayloadContent[payloadIndex].DNSSettings) {
        currentConfig.PayloadContent[payloadIndex].DNSSettings = {};
    }
    
    currentConfig.PayloadContent[payloadIndex].DNSSettings[field] = value;
    syncJSONFromForm();
}

function updateDomain(payloadIndex, domainIndex, value) {
    if (!currentConfig || !currentConfig.PayloadContent) return;
    
    const payload = currentConfig.PayloadContent[payloadIndex];
    if (!payload.DNSSettings) {
        payload.DNSSettings = {};
    }
    if (!payload.DNSSettings.SupplementalMatchDomains) {
        payload.DNSSettings.SupplementalMatchDomains = [];
    }
    
    payload.DNSSettings.SupplementalMatchDomains[domainIndex] = value;
    syncJSONFromForm();
    renderPayloads(currentConfig.PayloadContent);
}

function addDomain(payloadIndex) {
    if (!currentConfig || !currentConfig.PayloadContent) return;
    
    const payload = currentConfig.PayloadContent[payloadIndex];
    if (!payload.DNSSettings) {
        payload.DNSSettings = {};
    }
    if (!payload.DNSSettings.SupplementalMatchDomains) {
        payload.DNSSettings.SupplementalMatchDomains = [];
    }
    
    payload.DNSSettings.SupplementalMatchDomains.push('');
    syncJSONFromForm();
    renderPayloads(currentConfig.PayloadContent);
}

function removeDomain(payloadIndex, domainIndex) {
    if (!currentConfig || !currentConfig.PayloadContent) return;
    
    const payload = currentConfig.PayloadContent[payloadIndex];
    if (payload.DNSSettings && payload.DNSSettings.SupplementalMatchDomains) {
        payload.DNSSettings.SupplementalMatchDomains.splice(domainIndex, 1);
        syncJSONFromForm();
        renderPayloads(currentConfig.PayloadContent);
    }
}

function generateNewUUID(fieldId) {
    fetch('/api/generate-uuid', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById(fieldId).value = data.uuid;
        updateConfigFromForm();
    });
}

function generatePayloadUUID(payloadIndex) {
    fetch('/api/generate-uuid', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        updatePayloadField(payloadIndex, 'PayloadUUID', data.uuid);
        renderPayloads(currentConfig.PayloadContent);
    });
}

function syncJSONFromForm() {
    if (!currentConfig) return;
    
    const editor = document.getElementById('jsonEditorTextarea');
    if (editor && editor.offsetParent !== null) { // Only if visible
        try {
            editor.value = JSON.stringify(currentConfig, null, 2);
            updateEditorStatus();
        } catch (error) {
            console.error('Error syncing JSON:', error);
        }
    }
}

function syncFormFromJSON() {
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    try {
        const config = JSON.parse(editor.value);
        currentConfig = config;
        loadFormEditor(config);
    } catch (error) {
        // JSON invalid, skip sync
    }
}

function updateEditorStatus() {
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    const lineCount = editor.value.split('\n').length;
    document.getElementById('lineCount').textContent = `${lineCount} dòng`;
    
    // Validate JSON
    try {
        JSON.parse(editor.value);
        document.getElementById('editorStatus').textContent = '✓ JSON hợp lệ';
        document.getElementById('editorStatus').style.color = '#34C759';
    } catch (error) {
        document.getElementById('editorStatus').textContent = '✗ JSON không hợp lệ';
        document.getElementById('editorStatus').style.color = '#FF3B30';
    }
}

function formatJSON() {
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    try {
        const parsed = JSON.parse(editor.value);
        editor.value = JSON.stringify(parsed, null, 2);
        updateEditorStatus();
        syncFormFromJSON();
        showAlert('Đã format JSON thành công', 'success');
    } catch (error) {
        showAlert('JSON không hợp lệ, không thể format: ' + error.message, 'error');
    }
}

function minifyJSON() {
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    try {
        const parsed = JSON.parse(editor.value);
        editor.value = JSON.stringify(parsed);
        updateEditorStatus();
        syncFormFromJSON();
        showAlert('Đã minify JSON thành công', 'success');
    } catch (error) {
        showAlert('JSON không hợp lệ, không thể minify: ' + error.message, 'error');
    }
}

function validateJSON() {
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    try {
        JSON.parse(editor.value);
        showAlert('JSON hợp lệ!', 'success');
    } catch (error) {
        showAlert('JSON không hợp lệ: ' + error.message, 'error');
    }
}

function searchJSON() {
    const searchInput = document.getElementById('searchInput');
    const editor = document.getElementById('jsonEditorTextarea');
    if (!editor) return;
    
    const searchTerm = searchInput.value.trim();
    
    if (!searchTerm) {
        showAlert('Vui lòng nhập từ khóa tìm kiếm', 'warning');
        return;
    }
    
    const content = editor.value;
    const index = content.toLowerCase().indexOf(searchTerm.toLowerCase());
    
    if (index === -1) {
        showAlert('Không tìm thấy kết quả', 'warning');
        return;
    }
    
    // Highlight và scroll to result
    editor.focus();
    editor.setSelectionRange(index, index + searchTerm.length);
    editor.scrollTop = editor.scrollTop + (index / content.length) * editor.scrollHeight;
    
    showAlert(`Đã tìm thấy "${searchTerm}"`, 'success');
}

function generateUUID() {
    generateNewUUID('formPayloadUUID');
}

function saveFile() {
    // Get config from current mode
    let config = currentConfig;
    
    // If in JSON mode, parse from editor
    const jsonEditor = document.getElementById('jsonEditor');
    if (jsonEditor && jsonEditor.style.display !== 'none') {
        const editor = document.getElementById('jsonEditorTextarea');
        if (editor) {
            try {
                config = JSON.parse(editor.value);
            } catch (error) {
                showAlert('JSON không hợp lệ, vui lòng sửa lại: ' + error.message, 'error');
                return;
            }
        }
    }
    
    if (!config) {
        showAlert('Không có dữ liệu để lưu', 'error');
        return;
    }
    
    showLoading(true);
    
    // Get filename
    const fileName = prompt('Nhập tên file (mặc định: output.mobileconfig):', 'output.mobileconfig') || 'output.mobileconfig';
    
    fetch('/api/save', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            config: config,
            filename: fileName
        })
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        
        if (data.success) {
            currentConfig = config;
            document.getElementById('editorSection').style.display = 'none';
            document.getElementById('downloadSection').style.display = 'block';
            
            // Hiển thị thông tin kích thước file
            if (data.file_size) {
                displayFileSizeComparison(data.file_size);
            }
            
            // Hiển thị nút download file gốc nếu file gốc có chữ ký
            if (data.file_size && data.file_size.is_signed) {
                document.getElementById('downloadOriginalBtn').style.display = 'inline-flex';
            }
            
            showAlert('File đã được lưu thành công!', 'success');
        } else {
            showAlert(data.error || 'Lỗi khi lưu file', 'error');
        }
    })
    .catch(error => {
        showLoading(false);
        showAlert('Lỗi khi lưu file: ' + error.message, 'error');
    });
}

function downloadFile() {
    window.location.href = '/api/download';
    showAlert('Đang tải xuống file đã chỉnh sửa...', 'info');
}

function downloadOriginal() {
    window.location.href = '/api/download-original';
    showAlert('Đang tải xuống file gốc (có chữ ký)...', 'info');
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return (bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i];
}

function displayFileSizeComparison(fileSize) {
    const comparisonDiv = document.getElementById('fileSizeComparison');
    if (!comparisonDiv || !fileSize) return;
    
    const originalSize = fileSize.original || 0;
    const outputSize = fileSize.output || 0;
    const changePercent = fileSize.change_percent || 0;
    const isSigned = fileSize.is_signed || false;
    
    // Hiển thị kích thước
    document.getElementById('originalSize').textContent = formatFileSize(originalSize);
    document.getElementById('outputSize').textContent = formatFileSize(outputSize);
    
    // Hiển thị thay đổi
    const changeText = document.getElementById('sizeChangeText');
    const changeDiv = document.getElementById('sizeChange');
    
    if (originalSize > 0) {
        const diff = outputSize - originalSize;
        const diffFormatted = formatFileSize(Math.abs(diff));
        
        if (Math.abs(changePercent) < 1) {
            // Thay đổi không đáng kể
            changeText.textContent = `Không thay đổi đáng kể`;
            changeDiv.className = 'size-change size-neutral';
        } else if (changePercent < 0) {
            // File nhỏ hơn
            changeText.textContent = `Nhỏ hơn ${diffFormatted} (${Math.abs(changePercent).toFixed(1)}%)`;
            changeDiv.className = 'size-change size-decrease';
            if (isSigned) {
                changeText.textContent += ' (do không còn chữ ký số)';
            }
        } else {
            // File lớn hơn
            changeText.textContent = `Lớn hơn ${diffFormatted} (+${changePercent.toFixed(1)}%)`;
            changeDiv.className = 'size-change size-increase';
        }
    } else {
        changeText.textContent = 'Không có file gốc để so sánh';
        changeDiv.className = 'size-change size-neutral';
    }
    
    comparisonDiv.style.display = 'block';
}

function resetEditor() {
    if (confirm('Bạn có chắc muốn đóng editor? Dữ liệu chưa lưu sẽ bị mất.')) {
        // Cleanup
        fetch('/api/cleanup', {
            method: 'POST'
        });
        
        // Reset UI
        document.getElementById('uploadSection').style.display = 'block';
        document.getElementById('editorSection').style.display = 'none';
        document.getElementById('downloadSection').style.display = 'none';
        document.getElementById('fileInfo').style.display = 'none';
        const jsonEditor = document.getElementById('jsonEditorTextarea');
        if (jsonEditor) jsonEditor.value = '';
        document.getElementById('fileInput').value = '';
        
        currentConfig = null;
        originalConfig = null;
        
        showAlert('Đã reset editor', 'info');
    }
}

// Utility functions
function showLoading(show) {
    document.getElementById('loadingOverlay').style.display = show ? 'flex' : 'none';
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alertContainer');
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    
    const icon = {
        'success': 'fa-check-circle',
        'error': 'fa-exclamation-circle',
        'warning': 'fa-exclamation-triangle',
        'info': 'fa-info-circle'
    }[type] || 'fa-info-circle';
    
    alert.innerHTML = `
        <i class="fas ${icon}"></i>
        <span>${message}</span>
        <span class="alert-close" onclick="this.parentElement.remove()">×</span>
    `;
    
    alertContainer.appendChild(alert);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (alert.parentElement) {
            alert.remove();
        }
    }, 5000);
}

