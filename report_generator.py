"""
報告生成模組
支援JSON、CSV和HTML格式的報告
"""

import json
import csv
import os
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ReportGenerator:
    """報告生成器"""

    def __init__(self, output_dir="reports"):
        """
        初始化報告生成器
        
        Args:
            output_dir: 報告輸出目錄
        """
        self.output_dir = output_dir
        Path(output_dir).mkdir(exist_ok=True)

    def _format_size(self, size_bytes):
        """格式化檔案大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"

    def generate_json_report(self, detector, filename=None):
        """
        生成JSON格式報告
        
        Args:
            detector: DuplicateDetector實例
            filename: 輸出文件名 (默認為帶時間戳)
            
        Returns:
            報告文件路徑
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.json"
        
        filepath = os.path.join(self.output_dir, filename)
        
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'summary': detector.get_summary(),
            'duplicates': [],
            'similar_images': []
        }
        
        # 添加重複檔案信息
        for dup in detector.get_duplicates():
            report_data['duplicates'].append({
                'hash': dup['hash'],
                'count': dup['count'],
                'total_size': self._format_size(dup['size']),
                'files': dup['files']
            })
        
        # 添加相似圖像信息
        for group in detector.get_similar_images():
            report_data['similar_images'].append({
                'group_id': len(report_data['similar_images']),
                'count': group['count'],
                'similarity': f"{group['similarity']}%",
                'files': group['group']
            })
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            logger.info(f"JSON報告已生成: {filepath}")
        except Exception as e:
            logger.error(f"生成JSON報告失敗: {e}")
            return None
        
        return filepath

    def generate_csv_report(self, detector, filename=None):
        """
        生成CSV格式報告
        
        Args:
            detector: DuplicateDetector實例
            filename: 輸出文件名 (默認為帶時間戳)
            
        Returns:
            報告文件路徑
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.csv"
        
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # 寫入標題
                writer.writerow(['類型', '索引', '文件數量', '相似度', '文件路徑'])
                
                # 寫入重複檔案
                for idx, dup in enumerate(detector.get_duplicates(), 1):
                    for file_idx, file_path in enumerate(dup['files']):
                        writer.writerow(['重複', idx, dup['count'], '100%', file_path])
                
                # 寫入相似圖像
                for idx, group in enumerate(detector.get_similar_images(), 1):
                    for file_idx, file_path in enumerate(group['group']):
                        writer.writerow(['相似', idx, group['count'], f"{group['similarity']}%", file_path])
            
            logger.info(f"CSV報告已生成: {filepath}")
        except Exception as e:
            logger.error(f"生成CSV報告失敗: {e}")
            return None
        
        return filepath

    def generate_html_report(self, detector, filename=None):
        """
        生成HTML格式報告
        
        Args:
            detector: DuplicateDetector實例
            filename: 輸出文件名 (默認為帶時間戳)
            
        Returns:
            報告文件路徑
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.html"
        
        filepath = os.path.join(self.output_dir, filename)
        summary = detector.get_summary()
        
        html_content = f"""
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>重複檔案圖片檢測報告</title>
    <style>
        body {{
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #3498db;
            margin-top: 30px;
        }}
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .summary-item {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}
        .summary-item.duplicates {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }}
        .summary-item.similar {{
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }}
        .summary-item h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
            opacity: 0.9;
        }}
        .summary-item .value {{
            font-size: 32px;
            font-weight: bold;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th {{
            background-color: #3498db;
            color: white;
            padding: 12px;
            text-align: left;
        }}
        td {{
            padding: 10px 12px;
            border-bottom: 1px solid #ddd;
            word-break: break-all;
        }}
        tr:hover {{
            background-color: #f9f9f9;
        }}
        .file-path {{
            font-family: 'Courier New', monospace;
            font-size: 12px;
            color: #666;
        }}
        .badge {{
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }}
        .badge.duplicate {{
            background-color: #f5576c;
            color: white;
        }}
        .badge.similar {{
            background-color: #4facfe;
            color: white;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #999;
            font-size: 12px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔍 重複檔案圖片檢測報告</h1>
        <p>生成時間: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        
        <div class="summary">
            <div class="summary-item">
                <h3>總掃描檔案</h3>
                <div class="value">{summary['total_files']}</div>
            </div>
            <div class="summary-item duplicates">
                <h3>重複檔案</h3>
                <div class="value">{summary['total_duplicates']}</div>
            </div>
            <div class="summary-item">
                <h3>佔用空間</h3>
                <div class="value">{self._format_size(summary['duplicate_size'])}</div>
            </div>
            <div class="summary-item similar">
                <h3>相似組數</h3>
                <div class="value">{summary['similar_groups']}</div>
            </div>
        </div>
        
        <h2>📋 精確重複檔案</h2>
        {'<table>' if detector.get_duplicates() else '<p>未找到重複檔案</p>'}
"""
        
        if detector.get_duplicates():
            html_content += """
            <tr>
                <th>組ID</th>
                <th>文件數量</th>
                <th>哈希值</th>
                <th>文件路徑</th>
            </tr>
"""
            for idx, dup in enumerate(detector.get_duplicates(), 1):
                for file_idx, file_path in enumerate(dup['files']):
                    if file_idx == 0:
                        html_content += f"""
                <tr>
                    <td>{idx}</td>
                    <td>{dup['count']}</td>
                    <td><code>{dup['hash'][:16]}...</code></td>
                    <td><span class="file-path">{file_path}</span></td>
                </tr>
"""
                    else:
                        html_content += f"""
                <tr>
                    <td></td>
                    <td></td>
                    <td></td>
                    <td><span class="file-path">{file_path}</span></td>
                </tr>
"""
            html_content += "</table>"
        
        html_content += f"""
        <h2>🎨 相似圖像</h2>
        {'<table>' if detector.get_similar_images() else '<p>未找到相似圖像</p>'}
"""
        
        if detector.get_similar_images():
            html_content += """
            <tr>
                <th>組ID</th>
                <th>相似度</th>
                <th>文件數量</th>
                <th>文件路徑</th>
            </tr>
"""
            for idx, group in enumerate(detector.get_similar_images(), 1):
                for file_idx, file_path in enumerate(group['group']):
                    if file_idx == 0:
                        html_content += f"""
                <tr>
                    <td>{idx}</td>
                    <td><span class="badge similar">{group['similarity']}%</span></td>
                    <td>{group['count']}</td>
                    <td><span class="file-path">{file_path}</span></td>
                </tr>
"""
                    else:
                        html_content += f"""
                <tr>
                    <td></td>
                    <td></td>
                    <td></td>
                    <td><span class="file-path">{file_path}</span></td>
                </tr>
"""
            html_content += "</table>"
        
        html_content += f"""
        <div class="footer">
            <p>此報告由重複檔案圖片檢測工具自動生成</p>
        </div>
    </div>
</body>
</html>
"""
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            logger.info(f"HTML報告已生成: {filepath}")
        except Exception as e:
            logger.error(f"生成HTML報告失敗: {e}")
            return None
        
        return filepath
