"""
Flask Web UI 介面
提供圖形化界面進行重複檔案檢測
"""

from flask import Flask, render_template_string, request, jsonify, send_file
from flask_cors import CORS
import os
import json
import logging
from duplicate_detector import DuplicateDetector
from report_generator import ReportGenerator
from image_analyzer import ImageAnalyzer

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# 全局檢測器實例
detector = None
report_gen = ReportGenerator()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🔍 重複檔案圖片檢測工具</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        header {
            text-align: center;
            color: white;
            margin-bottom: 40px;
        }
        
        header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        header p {
            font-size: 1.1em;
            opacity: 0.9;
        }
        
        .main-card {
            background: white;
            border-radius: 12px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            margin-bottom: 30px;
        }
        
        .settings {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .setting-group {
            display: flex;
            flex-direction: column;
        }
        
        label {
            font-weight: 600;
            margin-bottom: 8px;
            color: #333;
        }
        
        input[type="text"],
        input[type="number"],
        input[type="range"],
        select {
            padding: 10px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 6px;
            font-size: 1em;
            transition: border-color 0.3s;
        }
        
        input[type="text"]:focus,
        input[type="number"]:focus,
        select:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .range-container {
            display: flex;
            align-items: center;
            gap: 15px;
        }
        
        input[type="range"] {
            flex: 1;
        }
        
        .range-value {
            min-width: 60px;
            text-align: center;
            font-weight: 600;
            color: #667eea;
        }
        
        .button-group {
            display: flex;
            gap: 15px;
            margin-bottom: 30px;
        }
        
        button {
            padding: 12px 25px;
            border: none;
            border-radius: 6px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            flex: 1;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
        }
        
        .btn-secondary {
            background: #f5f5f5;
            color: #333;
            flex: 1;
        }
        
        .btn-secondary:hover {
            background: #e0e0e0;
        }
        
        .btn-success {
            background: #10b981;
            color: white;
        }
        
        .btn-success:hover {
            background: #059669;
        }
        
        .btn-danger {
            background: #ef4444;
            color: white;
        }
        
        .btn-danger:hover {
            background: #dc2626;
        }
        
        .progress-section {
            display: none;
        }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e0e0e0;
            border-radius: 4px;
            overflow: hidden;
            margin-bottom: 10px;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            width: 0%;
            transition: width 0.3s;
        }
        
        .progress-text {
            text-align: center;
            color: #666;
            font-size: 0.9em;
        }
        
        .results {
            display: none;
        }
        
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .summary-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }
        
        .summary-card.duplicates {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }
        
        .summary-card.similar {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }
        
        .summary-card h3 {
            font-size: 0.9em;
            opacity: 0.9;
            margin-bottom: 10px;
        }
        
        .summary-card .value {
            font-size: 2.5em;
            font-weight: bold;
        }
        
        .tabs {
            display: flex;
            border-bottom: 2px solid #e0e0e0;
            margin-bottom: 20px;
        }
        
        .tab-btn {
            padding: 12px 20px;
            background: none;
            border: none;
            cursor: pointer;
            font-weight: 600;
            color: #999;
            border-bottom: 3px solid transparent;
            transition: all 0.3s;
        }
        
        .tab-btn.active {
            color: #667eea;
            border-bottom-color: #667eea;
        }
        
        .tab-content {
            display: none;
        }
        
        .tab-content.active {
            display: block;
        }
        
        .file-list {
            max-height: 400px;
            overflow-y: auto;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
        }
        
        .file-group {
            padding: 15px;
            border-bottom: 1px solid #e0e0e0;
        }
        
        .file-group:last-child {
            border-bottom: none;
        }
        
        .group-header {
            font-weight: 600;
            color: #667eea;
            margin-bottom: 10px;
        }
        
        .file-item {
            padding: 8px;
            background: #f9f9f9;
            border-radius: 4px;
            margin-bottom: 8px;
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
            word-break: break-all;
            color: #666;
        }
        
        .alert {
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 20px;
            display: none;
        }
        
        .alert.success {
            background: #d1fae5;
            color: #065f46;
            border: 1px solid #a7f3d0;
        }
        
        .alert.error {
            background: #fee2e2;
            color: #7f1d1d;
            border: 1px solid #fecaca;
        }
        
        .alert.info {
            background: #dbeafe;
            color: #1e3a8a;
            border: 1px solid #bfdbfe;
        }
        
        .alert.show {
            display: block;
        }
        
        @media (max-width: 768px) {
            .settings {
                grid-template-columns: 1fr;
            }
            
            .button-group {
                flex-direction: column;
            }
            
            header h1 {
                font-size: 1.8em;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🔍 重複檔案圖片檢測工具</h1>
            <p>輕鬆找出並清理重複的圖像文件</p>
        </header>
        
        <div class="main-card">
            <div class="alert success" id="alertSuccess"></div>
            <div class="alert error" id="alertError"></div>
            <div class="alert info" id="alertInfo"></div>
            
            <h2>掃描設置</h2>
            <div class="settings">
                <div class="setting-group">
                    <label for="scanPath">掃描路徑：</label>
                    <input type="text" id="scanPath" placeholder="輸入要掃描的目錄路徑" value=".">
                </div>
                
                <div class="setting-group">
                    <label for="similarityThreshold">相似度閾值：</label>
                    <div class="range-container">
                        <input type="range" id="similarityThreshold" min="0" max="100" value="85" step="1">
                        <span class="range-value" id="thresholdValue">85%</span>
                    </div>
                </div>
            </div>
            
            <div class="button-group">
                <button class="btn-primary" onclick="startScan()">🚀 開始掃描</button>
                <button class="btn-secondary" onclick="resetForm()">🔄 重置</button>
            </div>
            
            <div class="progress-section" id="progressSection">
                <div class="progress-bar">
                    <div class="progress-fill" id="progressFill"></div>
                </div>
                <div class="progress-text" id="progressText">準備中...</div>
            </div>
        </div>
        
        <div class="main-card results" id="resultsCard">
            <h2>掃描結果</h2>
            
            <div class="summary-grid">
                <div class="summary-card">
                    <h3>總掃描文件</h3>
                    <div class="value" id="totalFiles">0</div>
                </div>
                <div class="summary-card duplicates">
                    <h3>重複文件</h3>
                    <div class="value" id="totalDuplicates">0</div>
                </div>
                <div class="summary-card">
                    <h3>節省空間</h3>
                    <div class="value" id="savedSpace">0 MB</div>
                </div>
                <div class="summary-card similar">
                    <h3>相似組數</h3>
                    <div class="value" id="similarGroups">0</div>
                </div>
            </div>
            
            <div class="tabs">
                <button class="tab-btn active" onclick="switchTab('duplicates')">📋 精確重複</button>
                <button class="tab-btn" onclick="switchTab('similar')">🎨 相似圖像</button>
                <button class="tab-btn" onclick="switchTab('reports')">📊 報告</button>
            </div>
            
            <div class="tab-content active" id="duplicates-tab">
                <div class="file-list" id="duplicatesList"></div>
            </div>
            
            <div class="tab-content" id="similar-tab">
                <div class="file-list" id="similarList"></div>
            </div>
            
            <div class="tab-content" id="reports-tab">
                <div class="button-group">
                    <button class="btn-primary" onclick="generateReport('json')">📄 生成 JSON</button>
                    <button class="btn-primary" onclick="generateReport('csv')">📊 生成 CSV</button>
                    <button class="btn-primary" onclick="generateReport('html')">🌐 生成 HTML</button>
                </div>
            </div>
            
            <div class="button-group" style="margin-top: 30px;">
                <button class="btn-danger" onclick="cleanupDuplicates()">🗑️ 清理重複文件</button>
                <button class="btn-secondary" onclick="resetResults()">返回</button>
            </div>
        </div>
    </div>
    
    <script>
        const thresholdInput = document.getElementById('similarityThreshold');
        const thresholdValue = document.getElementById('thresholdValue');
        
        thresholdInput.addEventListener('input', (e) => {
            thresholdValue.textContent = e.target.value + '%';
        });
        
        function startScan() {
            const scanPath = document.getElementById('scanPath').value;
            const threshold = document.getElementById('similarityThreshold').value;
            
            if (!scanPath) {
                showAlert('error', '請輸入掃描路徑');
                return;
            }
            
            document.getElementById('progressSection').style.display = 'block';
            document.getElementById('progressFill').style.width = '0%';
            document.getElementById('progressText').textContent = '掃描中...';
            
            fetch('/api/scan', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    directory: scanPath,
                    similarity_threshold: parseInt(threshold)
                })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    displayResults(data);
                    showAlert('success', '掃描完成！');
                } else {
                    showAlert('error', data.error || '掃描失敗');
                }
            })
            .catch(err => showAlert('error', '錯誤: ' + err));
        }
        
        function displayResults(data) {
            const summary = data.summary;
            document.getElementById('totalFiles').textContent = summary.total_files;
            document.getElementById('totalDuplicates').textContent = summary.total_duplicates;
            document.getElementById('savedSpace').textContent = formatSize(summary.duplicate_size);
            document.getElementById('similarGroups').textContent = summary.similar_groups;
            
            // 顯示重複檔案
            let dupHtml = '';
            data.duplicates.forEach((dup, idx) => {
                dupHtml += `<div class="file-group">
                    <div class="group-header">組 ${idx + 1} - ${dup.count} 個文件 (哈希: ${dup.hash.substring(0, 8)}...)</div>`;
                dup.files.forEach(file => {
                    dupHtml += `<div class="file-item">📄 ${file}</div>`;
                });
                dupHtml += `</div>`;
            });
            document.getElementById('duplicatesList').innerHTML = dupHtml || '<p>未找到重複檔案</p>';
            
            // 顯示相似圖像
            let simHtml = '';
            data.similar.forEach((group, idx) => {
                simHtml += `<div class="file-group">
                    <div class="group-header">組 ${idx + 1} - ${group.count} 個文件 (相似度: ${group.similarity}%)</div>`;
                group.files.forEach(file => {
                    simHtml += `<div class="file-item">🖼️ ${file}</div>`;
                });
                simHtml += `</div>`;
            });
            document.getElementById('similarList').innerHTML = simHtml || '<p>未找到相似圖像</p>';
            
            document.getElementById('progressSection').style.display = 'none';
            document.getElementById('resultsCard').style.display = 'block';
        }
        
        function switchTab(tab) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            document.getElementById(tab + '-tab').classList.add('active');
            event.target.classList.add('active');
        }
        
        function generateReport(format) {
            showAlert('info', `正在生成 ${format.toUpperCase()} 報告...`);
            fetch(`/api/generate-report/${format}`)
                .then(r => r.blob())
                .then(blob => {
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `report.${format}`;
                    a.click();
                    showAlert('success', '報告已下載');
                });
        }
        
        function cleanupDuplicates() {
            if (confirm('確定要刪除所有重複文件嗎？')) {
                fetch('/api/cleanup', { method: 'POST' })
                    .then(r => r.json())
                    .then(data => {
                        if (data.success) {
                            showAlert('success', `已刪除 ${data.removed_count} 個重複文件`);
                        } else {
                            showAlert('error', data.error);
                        }
                    });
            }
        }
        
        function resetResults() {
            document.getElementById('resultsCard').style.display = 'none';
            resetForm();
        }
        
        function resetForm() {
            document.getElementById('scanPath').value = '.';
            document.getElementById('similarityThreshold').value = 85;
            document.getElementById('thresholdValue').textContent = '85%';
            document.getElementById('progressSection').style.display = 'none';
        }
        
        function showAlert(type, message) {
            const alert = document.getElementById(`alert${type.charAt(0).toUpperCase() + type.slice(1)}`);
            alert.textContent = message;
            alert.classList.add('show');
            setTimeout(() => alert.classList.remove('show'), 5000);
        }
        
        function formatSize(bytes) {
            const units = ['B', 'KB', 'MB', 'GB'];
            let size = bytes;
            let unitIdx = 0;
            while (size >= 1024 && unitIdx < units.length - 1) {
                size /= 1024;
                unitIdx++;
            }
            return size.toFixed(2) + ' ' + units[unitIdx];
        }
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """主頁面"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/scan', methods=['POST'])
def scan_files():
    """掃描檔案"""
    global detector
    
    try:
        data = request.json
        directory = data.get('directory', '.')
        similarity_threshold = data.get('similarity_threshold', 85)
        
        if not os.path.isdir(directory):
            return jsonify({'success': False, 'error': '目錄不存在'})
        
        # 建立新的檢測器實例
        detector = DuplicateDetector(similarity_threshold=similarity_threshold)
        
        # 掃描目錄
        image_files = detector.scan_directory(directory, show_progress=True)
        
        if not image_files:
            return jsonify({'success': False, 'error': '未找到圖像檔案'})
        
        # 檢測重複
        detector.detect_exact_duplicates(image_files, show_progress=True)
        detector.detect_similar_images(image_files, show_progress=True)
        
        # 準備結果
        results = {
            'success': True,
            'summary': detector.get_summary(),
            'duplicates': detector.get_duplicates(),
            'similar': detector.get_similar_images()
        }
        
        logger.info("掃描完成")
        return jsonify(results)
    
    except Exception as e:
        logger.error(f"掃描錯誤: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/cleanup', methods=['POST'])
def cleanup():
    """清理重複檔案"""
    global detector
    
    if detector is None:
        return jsonify({'success': False, 'error': '尚未進行掃描'})
    
    try:
        removed = detector.remove_duplicates(keep_first=True, dry_run=False)
        logger.info(f"清理完成，已刪除 {len(removed)} 個檔案")
        return jsonify({'success': True, 'removed_count': len(removed)})
    except Exception as e:
        logger.error(f"清理錯誤: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/generate-report/<format>', methods=['GET'])
def generate_report(format):
    """生成報告"""
    global detector
    
    if detector is None:
        return jsonify({'success': False, 'error': '尚未進行掃描'}), 400
    
    try:
        if format == 'json':
            filepath = report_gen.generate_json_report(detector)
        elif format == 'csv':
            filepath = report_gen.generate_csv_report(detector)
        elif format == 'html':
            filepath = report_gen.generate_html_report(detector)
        else:
            return jsonify({'success': False, 'error': '不支援的格式'}), 400
        
        if filepath and os.path.exists(filepath):
            return send_file(filepath, as_attachment=True)
        else:
            return jsonify({'success': False, 'error': '報告生成失敗'}), 500
    
    except Exception as e:
        logger.error(f"報告生成錯誤: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    logger.info("啟動 Web 服務器...")
    app.run(debug=True, host='0.0.0.0', port=5000)
