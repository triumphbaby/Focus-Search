"""
Metadata Extractor Module - 元数据提取器
提取各类文件的元数据和内容
"""

from pathlib import Path
from typing import Dict, Optional
from PIL import Image
from PIL.ExifTags import TAGS
import logging

logger = logging.getLogger(__name__)


class MetadataExtractor:
    """元数据提取器"""

    @staticmethod
    def extract_image_metadata(file_path: str) -> Dict:
        """
        提取图片元数据

        Args:
            file_path: 图片文件路径

        Returns:
            元数据字典
        """
        metadata = {}

        try:
            with Image.open(file_path) as img:
                # 基础信息
                metadata['width'] = img.width
                metadata['height'] = img.height
                metadata['format'] = img.format
                metadata['mode'] = img.mode

                # EXIF信息
                exif_data = img._getexif()
                if exif_data:
                    exif = {}
                    for tag_id, value in exif_data.items():
                        tag = TAGS.get(tag_id, tag_id)
                        exif[tag] = str(value)
                    metadata['exif'] = exif

        except Exception as e:
            logger.warning(f"Failed to extract image metadata from {file_path}: {e}")

        return metadata

    @staticmethod
    def extract_text_content(file_path: str, max_chars: int = 10000) -> Optional[str]:
        """
        提取文本文件内容

        Args:
            file_path: 文本文件路径
            max_chars: 最大字符数

        Returns:
            文本内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(max_chars)
            return content
        except Exception as e:
            logger.warning(f"Failed to extract text content from {file_path}: {e}")
            return None

    @staticmethod
    def extract_pdf_metadata(file_path: str) -> Dict:
        """
        提取PDF元数据

        Args:
            file_path: PDF文件路径

        Returns:
            元数据字典
        """
        metadata = {}

        try:
            # 这里需要安装PyPDF2或pdfplumber
            # 由于MVP阶段暂不实现，返回空字典
            # 后续可以添加：
            # import PyPDF2
            # with open(file_path, 'rb') as f:
            #     pdf = PyPDF2.PdfReader(f)
            #     metadata['page_count'] = len(pdf.pages)
            #     metadata['info'] = pdf.metadata
            pass
        except Exception as e:
            logger.warning(f"Failed to extract PDF metadata from {file_path}: {e}")

        return metadata

    @staticmethod
    def extract_video_metadata(file_path: str) -> Dict:
        """
        提取视频元数据

        Args:
            file_path: 视频文件路径

        Returns:
            元数据字典
        """
        metadata = {}

        try:
            # 这里需要使用opencv-python
            # 由于MVP阶段暂不实现视频功能，返回空字典
            # 后续可以添加：
            # import cv2
            # video = cv2.VideoCapture(file_path)
            # metadata['width'] = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
            # metadata['height'] = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
            # metadata['fps'] = video.get(cv2.CAP_PROP_FPS)
            # metadata['frame_count'] = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
            # metadata['duration'] = metadata['frame_count'] / metadata['fps']
            # video.release()
            pass
        except Exception as e:
            logger.warning(f"Failed to extract video metadata from {file_path}: {e}")

        return metadata

    @staticmethod
    def extract_metadata(file_path: str, file_type: str) -> Dict:
        """
        根据文件类型提取相应的元数据

        Args:
            file_path: 文件路径
            file_type: 文件类型

        Returns:
            元数据字典
        """
        metadata = {}

        # 图片文件
        if file_type in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']:
            metadata = MetadataExtractor.extract_image_metadata(file_path)

        # PDF文件
        elif file_type == 'pdf':
            metadata = MetadataExtractor.extract_pdf_metadata(file_path)

        # 视频文件
        elif file_type in ['mp4', 'avi', 'mkv', 'mov', 'wmv']:
            metadata = MetadataExtractor.extract_video_metadata(file_path)

        return metadata

    @staticmethod
    def extract_content(file_path: str, file_type: str) -> Optional[str]:
        """
        提取文件可索引的文本内容

        Args:
            file_path: 文件路径
            file_type: 文件类型

        Returns:
            文本内容
        """
        # 纯文本文件
        if file_type in ['txt', 'md', 'json', 'xml', 'csv']:
            return MetadataExtractor.extract_text_content(file_path)

        # PDF文件（后续实现）
        # elif file_type == 'pdf':
        #     return MetadataExtractor.extract_pdf_text(file_path)

        # Word文档（后续实现）
        # elif file_type in ['docx', 'doc']:
        #     return MetadataExtractor.extract_word_text(file_path)

        return None


# 测试代码
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python metadata_extractor.py <file_path>")
        sys.exit(1)

    file_path = sys.argv[1]
    path = Path(file_path)

    if not path.exists():
        print(f"File not found: {file_path}")
        sys.exit(1)

    file_type = path.suffix.lstrip('.').lower()
    print(f"Extracting metadata from: {file_path}")
    print(f"File type: {file_type}")

    metadata = MetadataExtractor.extract_metadata(file_path, file_type)
    print(f"\nMetadata:")
    for key, value in metadata.items():
        print(f"  {key}: {value}")

    content = MetadataExtractor.extract_content(file_path, file_type)
    if content:
        print(f"\nContent preview (first 200 chars):")
        print(content[:200])
