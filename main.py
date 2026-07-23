"""
命令行界面 (CLI)
用於在命令行中運行重複檔案檢測
"""

import argparse
import logging
import sys
from pathlib import Path

from duplicate_detector import DuplicateDetector
from report_generator import ReportGenerator

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description='🔍 重複檔案圖片檢測工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 掃描當前目錄
  python main.py .
  
  # 掃描特定目錄並指定相似度閾值
  python main.py /path/to/images --threshold 80
  
  # 生成報告
  python main.py /path/to/images --report html --output ./reports
  
  # 清理重複檔案
  python main.py /path/to/images --cleanup
  
  # 執行完整流程
  python main.py /path/to/images --threshold 85 --report json --cleanup
        """
    )
    
    parser.add_argument(
        'directory',
        help='要掃描的目錄路徑'
    )
    
    parser.add_argument(
        '--threshold',
        type=int,
        default=85,
        help='相似度閾值 (0-100，默認: 85)'
    )
    
    parser.add_argument(
        '--report',
        choices=['json', 'csv', 'html', 'all'],
        help='生成報告格式'
    )
    
    parser.add_argument(
        '--output',
        default='reports',
        help='報告輸出目錄 (默認: ./reports)'
    )
    
    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='自動刪除重複檔案'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='模擬刪除（不實際刪除）'
    )
    
    args = parser.parse_args()
    
    # 驗證目錄
    if not Path(args.directory).is_dir():
        logger.error(f"目錄不存在: {args.directory}")
        sys.exit(1)
    
    # 驗證閾值
    if not 0 <= args.threshold <= 100:
        logger.error("相似度閾值必須在 0-100 之間")
        sys.exit(1)
    
    try:
        # 建立檢測器
        logger.info("初始化檢測器...")
        detector = DuplicateDetector(similarity_threshold=args.threshold)
        
        # 掃描目錄
        logger.info(f"掃描目錄: {args.directory}")
        image_files = detector.scan_directory(args.directory, show_progress=True)
        
        if not image_files:
            logger.warning("未找到圖像檔案")
            sys.exit(1)
        
        # 檢測重複
        logger.info("檢測精確重複...")
        detector.detect_exact_duplicates(image_files, show_progress=True)
        
        logger.info(f"檢測相似圖像 (閾值: {args.threshold}%)...")
        detector.detect_similar_images(image_files, show_progress=True)
        
        # 顯示摘要
        print_summary(detector)
        
        # 生成報告
        if args.report:
            logger.info("生成報告...")
            report_gen = ReportGenerator(args.output)
            
            if args.report == 'all':
                formats = ['json', 'csv', 'html']
            else:
                formats = [args.report]
            
            for fmt in formats:
                if fmt == 'json':
                    filepath = report_gen.generate_json_report(detector)
                elif fmt == 'csv':
                    filepath = report_gen.generate_csv_report(detector)
                elif fmt == 'html':
                    filepath = report_gen.generate_html_report(detector)
                
                if filepath:
                    logger.info(f"✅ {fmt.upper()} 報告已生成: {filepath}")
        
        # 清理重複檔案
        if args.cleanup:
            logger.info("清理重複檔案...")
            removed = detector.remove_duplicates(
                keep_first=True,
                dry_run=args.dry_run
            )
            
            if args.dry_run:
                logger.info(f"[模擬] 將刪除 {len(removed)} 個檔案")
                for file_path in removed:
                    logger.info(f"  - {file_path}")
            else:
                logger.info(f"✅ 已刪除 {len(removed)} 個檔案")
        
        logger.info("完成！")
    
    except Exception as e:
        logger.error(f"錯誤: {e}", exc_info=True)
        sys.exit(1)


def print_summary(detector):
    """打印掃描摘要"""
    summary = detector.get_summary()
    
    print("\n" + "="*60)
    print("📊 掃描摘要")
    print("="*60)
    print(f"總掃描檔案數:      {summary['total_files']}")
    print(f"重複檔案數:        {summary['total_duplicates']}")
    print(f"可節省空間:        {format_size(summary['duplicate_size'])}")
    print(f"相似圖像組數:      {summary['similar_groups']}")
    print("="*60)
    
    # 顯示詳細信息
    duplicates = detector.get_duplicates()
    if duplicates:
        print(f"\n🔗 精確重複 ({len(duplicates)} 組):")
        for idx, dup in enumerate(duplicates[:5], 1):
            print(f"\n  組 {idx}:")
            print(f"    數量: {dup['count']} 個檔案")
            print(f"    哈希: {dup['hash'][:16]}...")
            print(f"    檔案:")
            for file in dup['files'][:3]:
                print(f"      - {file}")
            if len(dup['files']) > 3:
                print(f"      ... 及 {len(dup['files']) - 3} 個其他檔案")
        
        if len(duplicates) > 5:
            print(f"\n  ... 及 {len(duplicates) - 5} 組重複檔案")
    
    similar = detector.get_similar_images()
    if similar:
        print(f"\n🎨 相似圖像 ({len(similar)} 組):")
        for idx, group in enumerate(similar[:5], 1):
            print(f"\n  組 {idx}:")
            print(f"    數量: {group['count']} 個檔案")
            print(f"    相似度: {group['similarity']}%")
            print(f"    檔案:")
            for file in group['group'][:3]:
                print(f"      - {file}")
            if len(group['group']) > 3:
                print(f"      ... 及 {len(group['group']) - 3} 個其他檔案")
        
        if len(similar) > 5:
            print(f"\n  ... 及 {len(similar) - 5} 組相似圖像")
    
    print()


def format_size(size_bytes):
    """格式化檔案大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


if __name__ == '__main__':
    main()
