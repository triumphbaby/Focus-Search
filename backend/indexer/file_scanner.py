"""
File Scanner Module - 文件扫描器
递归扫描指定目录，提取文件信息
"""

import os
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Callable, Optional
import logging
import threading

logger = logging.getLogger(__name__)


class FileScanner:
    """文件扫描器"""

    # 支持的文件类型
    SUPPORTED_EXTENSIONS = {
        'images': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp'],
        'documents': ['txt', 'pdf', 'docx', 'doc', 'xlsx', 'pptx'],
        'videos': ['mp4', 'avi', 'mkv', 'mov', 'wmv']
    }

    # 忽略的目录和文件模式
    IGNORE_PATTERNS = [
        'node_modules',
        '.git',
        '__pycache__',
        'venv',
        'env',
        '.venv',
        'AppData',
        'ProgramData',
        '$RECYCLE.BIN',
        'System Volume Information'
    ]

    def __init__(self, max_file_size_mb: int = 100):
        """
        初始化文件扫描器

        Args:
            max_file_size_mb: 最大文件大小限制（MB）
        """
        self.max_file_size = max_file_size_mb * 1024 * 1024  # 转换为字节
        self.is_scanning = False
        self.scan_progress = 0
        self.total_files_scanned = 0
        self.scan_thread = None

    def should_ignore(self, path: Path) -> bool:
        """
        判断是否应该忽略该路径

        Args:
            path: 文件或目录路径

        Returns:
            是否忽略
        """
        path_str = str(path).lower()

        # 检查忽略模式
        for pattern in self.IGNORE_PATTERNS:
            if pattern.lower() in path_str:
                return True

        # 忽略隐藏文件/文件夹
        if path.name.startswith('.'):
            return True

        # 忽略临时文件
        if path.suffix.lower() in ['.tmp', '.temp', '.log', '.bak']:
            return True

        return False

    def get_file_extension(self, path: Path) -> str:
        """
        获取文件扩展名（小写，不含点）

        Args:
            path: 文件路径

        Returns:
            扩展名
        """
        return path.suffix.lstrip('.').lower()

    def is_supported_file(self, path: Path) -> bool:
        """
        判断文件是否为支持的类型

        Args:
            path: 文件路径

        Returns:
            是否支持
        """
        if not path.is_file():
            return False

        ext = self.get_file_extension(path)
        for file_types in self.SUPPORTED_EXTENSIONS.values():
            if ext in file_types:
                return True
        return False

    def get_file_info(self, path: Path) -> Optional[Dict]:
        """
        获取文件信息

        Args:
            path: 文件路径

        Returns:
            文件信息字典
        """
        try:
            stat = path.stat()

            # 检查文件大小限制
            if stat.st_size > self.max_file_size:
                logger.debug(f"File too large, skipping: {path} ({stat.st_size} bytes)")
                return None

            return {
                'path': str(path.resolve()),
                'filename': path.name,
                'filetype': self.get_file_extension(path),
                'size': stat.st_size,
                'created_at': datetime.fromtimestamp(stat.st_ctime),
                'modified_at': datetime.fromtimestamp(stat.st_mtime)
            }
        except (OSError, PermissionError) as e:
            logger.warning(f"Cannot access file {path}: {e}")
            return None

    def scan_directory(
        self,
        directory: str,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> List[Dict]:
        """
        扫描单个目录

        Args:
            directory: 目录路径
            progress_callback: 进度回调函数(当前文件数, 总文件数)

        Returns:
            文件信息列表
        """
        directory_path = Path(directory)
        if not directory_path.exists() or not directory_path.is_dir():
            logger.error(f"Invalid directory: {directory}")
            return []

        logger.info(f"Scanning directory: {directory}")
        files_info = []
        files_count = 0

        try:
            # 递归遍历目录
            for root, dirs, files in os.walk(directory_path):
                root_path = Path(root)

                # 过滤需要忽略的目录
                dirs[:] = [d for d in dirs if not self.should_ignore(root_path / d)]

                for filename in files:
                    file_path = root_path / filename

                    # 忽略特定文件
                    if self.should_ignore(file_path):
                        continue

                    # 检查是否为支持的文件类型
                    if not self.is_supported_file(file_path):
                        continue

                    # 获取文件信息
                    file_info = self.get_file_info(file_path)
                    if file_info:
                        files_info.append(file_info)
                        files_count += 1

                        # 更新进度
                        if progress_callback:
                            progress_callback(files_count, files_count)

                        # 每100个文件记录一次
                        if files_count % 100 == 0:
                            logger.info(f"Scanned {files_count} files...")

        except PermissionError as e:
            logger.error(f"Permission denied when scanning {directory}: {e}")
        except Exception as e:
            logger.error(f"Error scanning directory {directory}: {e}")

        logger.info(f"Scan completed: {files_count} files found in {directory}")
        return files_info

    def scan_multiple_directories(
        self,
        directories: List[str],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> List[Dict]:
        """
        扫描多个目录

        Args:
            directories: 目录路径列表
            progress_callback: 进度回调函数

        Returns:
            文件信息列表
        """
        all_files = []
        total_files = 0

        for directory in directories:
            files = self.scan_directory(directory, progress_callback)
            all_files.extend(files)
            total_files += len(files)

        logger.info(f"Total scan completed: {total_files} files found")
        self.total_files_scanned = total_files
        return all_files

    def scan_async(
        self,
        directories: List[str],
        callback: Callable[[List[Dict]], None],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ):
        """
        异步扫描（在后台线程中执行）

        Args:
            directories: 目录路径列表
            callback: 扫描完成回调函数
            progress_callback: 进度回调函数
        """
        if self.is_scanning:
            logger.warning("Scan already in progress")
            return

        def scan_worker():
            self.is_scanning = True
            try:
                files = self.scan_multiple_directories(directories, progress_callback)
                callback(files)
            finally:
                self.is_scanning = False

        self.scan_thread = threading.Thread(target=scan_worker, daemon=True)
        self.scan_thread.start()

    def get_quick_scan_paths(self) -> List[str]:
        """
        获取快速扫描的常用路径

        Returns:
            常用目录列表
        """
        user_home = Path.home()
        quick_paths = []

        common_dirs = [
            'Desktop',
            'Documents',
            'Downloads',
            'Pictures',
            'Videos'
        ]

        for dir_name in common_dirs:
            dir_path = user_home / dir_name
            if dir_path.exists():
                quick_paths.append(str(dir_path))

        return quick_paths

    def estimate_scan_time(self, directory: str) -> float:
        """
        估算扫描时间（秒）

        Args:
            directory: 目录路径

        Returns:
            预估时间（秒）
        """
        # 简单估算：假设每个文件需要0.001秒
        try:
            file_count = sum(1 for _ in Path(directory).rglob('*') if _.is_file())
            return file_count * 0.001
        except:
            return 0

    def get_scan_stats(self) -> Dict:
        """
        获取扫描统计信息

        Returns:
            统计信息字典
        """
        return {
            'is_scanning': self.is_scanning,
            'progress': self.scan_progress,
            'total_files_scanned': self.total_files_scanned
        }


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    scanner = FileScanner()

    # 获取快速扫描路径
    scan_paths = scanner.get_quick_scan_paths()
    print(f"Quick scan paths: {scan_paths}")

    # 扫描第一个路径（如果存在）
    if scan_paths:
        test_path = scan_paths[0]
        print(f"\nScanning: {test_path}")

        files = scanner.scan_directory(
            test_path,
            progress_callback=lambda current, total: print(f"Progress: {current}/{total}")
        )

        print(f"\nFound {len(files)} files")
        if files:
            print("\nFirst 5 files:")
            for file in files[:5]:
                print(f"  - {file['filename']} ({file['filetype']}, {file['size']} bytes)")
