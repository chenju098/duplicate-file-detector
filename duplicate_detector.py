"""
重複檔案圖片檢測器核心邏輯
支援精確重複檢測和相似圖片檢測
"""

import os
import hashlib
import json
import csv
from pathlib import Path
from collections import defaultdict
from tqdm import tqdm
import logging

from image_analyzer import ImageAnalyzer

logger = logging.getLogger(__name__)


class DuplicateDetector:
    """重複檔案檢測器"""

    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.ico'}

    def __init__(self, similarity_threshold=85):
        """
        初始化檢測器
        
        Args:
            similarity_threshold: 相似度閾值 (0-100)
        """
        self.similarity_threshold = similarity_threshold
        self.file_hashes = {}  # MD5哈希映射
        self.perceptual_hashes = {}  # 感知哈希映射
        self.duplicates = []  # 檢測到的重複檔案
        self.similar_groups = []  # 相似圖片分組
        self.scan_results = {
            'total_files': 0,
            'total_duplicates': 0,
            'duplicate_size': 0,
            'similar_groups': 0
        }

    def get_file_hash(self, file_path, algorithm='md5'):
        """
        計算檔案的哈希值
        
        Args:
            file_path: 檔案路徑
            algorithm: 哈希算法 ('md5' 或 'sha256')
            
        Returns:
            哈希值字符串
        """
        hash_obj = hashlib.md5() if algorithm == 'md5' else hashlib.sha256()
        
        try:
            with open(file_path, 'rb') as f:
                while chunk := f.read(8192):
                    hash_obj.update(chunk)
            return hash_obj.hexdigest()
        except Exception as e:
            logger.error(f"計算文件哈希失敗 {file_path}: {e}")
            return None

    def is_image_file(self, file_path):
        """檢查是否為圖像文件"""
        return Path(file_path).suffix.lower() in self.SUPPORTED_FORMATS

    def scan_directory(self, directory_path, show_progress=True):
        """
        掃描目錄中的圖像文件
        
        Args:
            directory_path: 目錄路徑
            show_progress: 是否顯示進度條
            
        Returns:
            找到的圖像文件列表
        """
        logger.info(f"開始掃描目錄: {directory_path}")
        image_files = []
        
        try:
            for root, dirs, files in os.walk(directory_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    if self.is_image_file(file_path):
                        image_files.append(file_path)
        except Exception as e:
            logger.error(f"掃描目錄失敗: {e}")
            return []
        
        logger.info(f"找到 {len(image_files)} 個圖像文件")
        self.scan_results['total_files'] = len(image_files)
        return image_files

    def detect_exact_duplicates(self, image_files, show_progress=True):
        """
        檢測精確重複的圖像
        
        Args:
            image_files: 圖像文件列表
            show_progress: 是否顯示進度條
        """
        logger.info("開始檢測精確重複檔案...")
        
        hash_map = defaultdict(list)
        iterator = tqdm(image_files, desc="計算MD5哈希", disable=not show_progress)
        
        for file_path in iterator:
            try:
                file_hash = self.get_file_hash(file_path, 'md5')
                if file_hash:
                    self.file_hashes[file_path] = file_hash
                    hash_map[file_hash].append(file_path)
            except Exception as e:
                logger.error(f"處理檔案失敗 {file_path}: {e}")
        
        # 提取重複檔案
        for file_hash, files in hash_map.items():
            if len(files) > 1:
                self.duplicates.append({
                    'hash': file_hash,
                    'files': files,
                    'count': len(files),
                    'size': os.path.getsize(files[0]) if os.path.exists(files[0]) else 0
                })
        
        total_duplicates = sum(dup['count'] - 1 for dup in self.duplicates)
        total_size = sum(dup['size'] * (dup['count'] - 1) for dup in self.duplicates)
        
        self.scan_results['total_duplicates'] = total_duplicates
        self.scan_results['duplicate_size'] = total_size
        
        logger.info(f"檢測到 {len(self.duplicates)} 組重複檔案")
        logger.info(f"總計 {total_duplicates} 個重複文件，占用空間: {self._format_size(total_size)}")

    def detect_similar_images(self, image_files, show_progress=True):
        """
        檢測相似的圖像
        
        Args:
            image_files: 圖像文件列表
            show_progress: 是否顯示進度條
        """
        logger.info(f"開始檢測相似圖像 (閾值: {self.similarity_threshold}%)...")
        
        # 計算所有圖像的感知哈希
        iterator = tqdm(image_files, desc="計算感知哈希", disable=not show_progress)
        for file_path in iterator:
            try:
                phash = ImageAnalyzer.calculate_perceptual_hash(file_path)
                if phash:
                    self.perceptual_hashes[file_path] = phash
            except Exception as e:
                logger.error(f"計算感知哈希失敗 {file_path}: {e}")
        
        # 比較相似度
        processed = set()
        similar_map = defaultdict(list)
        
        file_list = list(self.perceptual_hashes.keys())
        iterator = tqdm(range(len(file_list)), desc="比較相似度", disable=not show_progress)
        
        for i in iterator:
            for j in range(i + 1, len(file_list)):
                file1 = file_list[i]
                file2 = file_list[j]
                
                key = tuple(sorted([file1, file2]))
                if key in processed:
                    continue
                
                processed.add(key)
                
                hash1 = self.perceptual_hashes[file1]
                hash2 = self.perceptual_hashes[file2]
                
                similarity = ImageAnalyzer.calculate_similarity_percentage(hash1, hash2)
                
                if similarity >= self.similarity_threshold:
                    similar_map[file1].append({
                        'file': file2,
                        'similarity': similarity
                    })
        
        # 組織相似組
        visited = set()
        for file_path, similar_files in similar_map.items():
            if file_path not in visited:
                group = [file_path]
                visited.add(file_path)
                
                for sim_file in similar_files:
                    if sim_file['file'] not in visited:
                        group.append(sim_file['file'])
                        visited.add(sim_file['file'])
                
                if len(group) > 1:
                    self.similar_groups.append({
                        'group': group,
                        'count': len(group),
                        'similarity': similar_files[0]['similarity'] if similar_files else 100
                    })
        
        self.scan_results['similar_groups'] = len(self.similar_groups)
        logger.info(f"檢測到 {len(self.similar_groups)} 組相似圖像")

    def remove_duplicates(self, keep_first=True, dry_run=True):
        """
        移除重複檔案
        
        Args:
            keep_first: 是否保留第一個檔案
            dry_run: 是否模擬運行（不實際刪除）
            
        Returns:
            刪除的檔案列表
        """
        removed_files = []
        
        for dup_group in self.duplicates:
            files = dup_group['files']
            files_to_remove = files[1:] if keep_first else files
            
            for file_path in files_to_remove:
                try:
                    if not dry_run and os.path.exists(file_path):
                        os.remove(file_path)
                        logger.info(f"已刪除: {file_path}")
                    removed_files.append(file_path)
                except Exception as e:
                    logger.error(f"刪除檔案失敗 {file_path}: {e}")
        
        return removed_files

    def _format_size(self, size_bytes):
        """格式化檔案大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"

    def get_summary(self):
        """獲取掃描摘要"""
        return self.scan_results

    def get_duplicates(self):
        """獲取重複檔案列表"""
        return self.duplicates

    def get_similar_images(self):
        """獲取相似圖像列表"""
        return self.similar_groups
