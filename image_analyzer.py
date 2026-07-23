"""
圖像相似度分析模組
用於比較圖像的相似度
"""

import cv2
import numpy as np
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class ImageAnalyzer:
    """圖像分析器 - 用於計算圖像相似度"""

    @staticmethod
    def calculate_perceptual_hash(image_path):
        """
        計算感知哈希 (Perceptual Hash)
        用於檢測視覺上相似的圖像
        
        Args:
            image_path: 圖像文件路徑
            
        Returns:
            圖像的感知哈希值 (64位)
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None
            
            # 縮小圖像到 8x8
            img = cv2.resize(img, (8, 8))
            # 轉換為灰度圖
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # 計算平均值
            avg = gray.mean()
            # 生成哈希
            hash_value = (gray > avg).flatten().astype(int)
            return ''.join(hash_value.astype(str))
        except Exception as e:
            logger.error(f"計算感知哈希失敗 {image_path}: {e}")
            return None

    @staticmethod
    def hamming_distance(hash1, hash2):
        """
        計算漢明距離 (Hamming Distance)
        用於比較兩個哈希值的相似度
        
        Args:
            hash1: 第一個哈希值
            hash2: 第二個哈希值
            
        Returns:
            漢明距離 (0-64)
        """
        if hash1 is None or hash2 is None:
            return float('inf')
        
        return sum(c1 != c2 for c1, c2 in zip(hash1, hash2))

    @staticmethod
    def calculate_similarity_percentage(hash1, hash2):
        """
        計算相似度百分比
        
        Args:
            hash1: 第一個哈希值
            hash2: 第二個哈希值
            
        Returns:
            相似度百分比 (0-100)
        """
        if hash1 is None or hash2 is None:
            return 0.0
        
        distance = ImageAnalyzer.hamming_distance(hash1, hash2)
        similarity = (64 - distance) / 64 * 100
        return round(similarity, 2)

    @staticmethod
    def calculate_ssim(image_path1, image_path2):
        """
        計算結構相似度指數 (SSIM)
        更精確的圖像相似度計算方法
        
        Args:
            image_path1: 第一個圖像路徑
            image_path2: 第二個圖像路徑
            
        Returns:
            SSIM相似度值 (0-1)
        """
        try:
            img1 = cv2.imread(image_path1, cv2.IMREAD_GRAYSCALE)
            img2 = cv2.imread(image_path2, cv2.IMREAD_GRAYSCALE)
            
            if img1 is None or img2 is None:
                return 0.0
            
            # 調整圖像大小為相同
            h1, w1 = img1.shape
            h2, w2 = img2.shape
            
            if h1 != h2 or w1 != w2:
                img2 = cv2.resize(img2, (w1, h1))
            
            # 計算SSIM
            c1, c2 = 6.5025, 58.5225
            mean1 = cv2.blur(img1, (11, 11))
            mean2 = cv2.blur(img2, (11, 11))
            mean1_sq = mean1 ** 2
            mean2_sq = mean2 ** 2
            mean1_mean2 = mean1 * mean2
            
            sigma1_sq = cv2.blur(img1**2, (11, 11)) - mean1_sq
            sigma2_sq = cv2.blur(img2**2, (11, 11)) - mean2_sq
            sigma12 = cv2.blur(img1*img2, (11, 11)) - mean1_mean2
            
            ssim_map = ((2*mean1_mean2 + c1) * (2*sigma12 + c2)) / \
                       ((mean1_sq + mean2_sq + c1) * (sigma1_sq + sigma2_sq + c2))
            
            return round(ssim_map.mean(), 4)
        except Exception as e:
            logger.error(f"計算SSIM失敗: {e}")
            return 0.0

    @staticmethod
    def get_image_info(image_path):
        """
        獲取圖像詳細信息
        
        Args:
            image_path: 圖像路徑
            
        Returns:
            包含圖像信息的字典
        """
        try:
            img = Image.open(image_path)
            return {
                'format': img.format,
                'size': img.size,
                'width': img.width,
                'height': img.height,
                'mode': img.mode
            }
        except Exception as e:
            logger.error(f"獲取圖像信息失敗 {image_path}: {e}")
            return None
