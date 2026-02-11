"""
Image Search Module - 图像搜索引擎
实现文搜图和图搜图功能
"""

import numpy as np
import faiss
from typing import List, Dict, Tuple, Optional
import logging
from pathlib import Path
from PIL import Image

from ai_models.clip_model import get_clip_model
from indexer.database import Database

logger = logging.getLogger(__name__)


class ImageSearchEngine:
    """图像搜索引擎"""

    def __init__(self, db: Database):
        """
        初始化图像搜索引擎

        Args:
            db: 数据库实例
        """
        self.db = db
        self.clip_model = None
        self.faiss_index = None
        self.file_ids = []  # FAISS索引对应的文件ID
        self.embedding_dim = 512  # CLIP ViT-B/32 的嵌入维度

    def initialize_clip(self):
        """初始化CLIP模型"""
        if self.clip_model is None:
            logger.info("Initializing CLIP model...")
            self.clip_model = get_clip_model()
            if not self.clip_model.is_loaded():
                logger.error("Failed to load CLIP model")
                return False
            logger.info("CLIP model initialized")
        return True

    def build_faiss_index(self, force_rebuild: bool = False):
        """
        构建FAISS索引

        Args:
            force_rebuild: 是否强制重建索引
        """
        if self.faiss_index is not None and not force_rebuild:
            logger.info("FAISS index already exists")
            return

        logger.info("Building FAISS index...")

        # 从数据库获取所有CLIP嵌入
        embeddings_data = self.db.get_embeddings_by_type('clip')

        if not embeddings_data:
            logger.warning("No embeddings found in database")
            # 创建空索引
            self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)  # Inner Product (余弦相似度)
            self.file_ids = []
            return

        # 提取文件ID和嵌入向量
        self.file_ids = [file_id for file_id, _ in embeddings_data]
        embeddings = np.array([emb for _, emb in embeddings_data], dtype=np.float32)

        # 归一化嵌入向量（用于余弦相似度）
        faiss.normalize_L2(embeddings)

        # 创建FAISS索引
        self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)
        self.faiss_index.add(embeddings)

        logger.info(f"FAISS index built with {len(self.file_ids)} vectors")

    def search_by_text(
        self,
        query_text: str,
        top_k: int = 20,
        threshold: float = 0.2
    ) -> List[Dict]:
        """
        文搜图：使用文本查询搜索相似图片

        Args:
            query_text: 查询文本
            top_k: 返回结果数量
            threshold: 相似度阈值

        Returns:
            搜索结果列表
        """
        if not self.initialize_clip():
            logger.error("CLIP model not available")
            return []

        if self.faiss_index is None or self.faiss_index.ntotal == 0:
            logger.warning("FAISS index is empty")
            return []

        try:
            # 编码查询文本
            query_embedding = self.clip_model.encode_text(query_text)
            query_embedding = query_embedding.astype(np.float32)

            # 归一化
            faiss.normalize_L2(query_embedding)

            # 在FAISS索引中搜索
            scores, indices = self.faiss_index.search(query_embedding, top_k)

            # 构建结果
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self.file_ids):
                    continue

                if score < threshold:
                    continue

                file_id = self.file_ids[idx]
                file_info = self.db.get_file_by_id(file_id)

                if file_info:
                    results.append({
                        'file_id': file_id,
                        'file_path': file_info['path'],
                        'filename': file_info['filename'],
                        'file_type': file_info['filetype'],
                        'score': float(score)
                    })

            logger.info(f"Text search '{query_text}': found {len(results)} results")
            return results

        except Exception as e:
            logger.error(f"Text search failed: {e}")
            return []

    def search_by_image(
        self,
        query_image_path: str,
        top_k: int = 20,
        threshold: float = 0.3
    ) -> List[Dict]:
        """
        图搜图：使用图片查询搜索相似图片

        Args:
            query_image_path: 查询图片路径
            top_k: 返回结果数量
            threshold: 相似度阈值

        Returns:
            搜索结果列表
        """
        if not self.initialize_clip():
            logger.error("CLIP model not available")
            return []

        if self.faiss_index is None or self.faiss_index.ntotal == 0:
            logger.warning("FAISS index is empty")
            return []

        try:
            # 编码查询图片
            query_embedding = self.clip_model.encode_image(query_image_path)
            query_embedding = query_embedding.astype(np.float32)

            # 归一化
            faiss.normalize_L2(query_embedding)

            # 在FAISS索引中搜索
            scores, indices = self.faiss_index.search(query_embedding, top_k)

            # 构建结果
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self.file_ids):
                    continue

                if score < threshold:
                    continue

                file_id = self.file_ids[idx]
                file_info = self.db.get_file_by_id(file_id)

                if file_info:
                    results.append({
                        'file_id': file_id,
                        'file_path': file_info['path'],
                        'filename': file_info['filename'],
                        'file_type': file_info['filetype'],
                        'score': float(score)
                    })

            logger.info(f"Image search: found {len(results)} results")
            return results

        except Exception as e:
            logger.error(f"Image search failed: {e}")
            return []

    def index_images(
        self,
        batch_size: int = 32,
        progress_callback: Optional[callable] = None
    ):
        """
        为数据库中的所有图片生成CLIP嵌入并构建索引

        Args:
            batch_size: 批处理大小
            progress_callback: 进度回调函数(当前数量, 总数量)
        """
        if not self.initialize_clip():
            logger.error("CLIP model not available")
            return

        # 获取所有图片文件
        image_files = self.db.get_all_image_files()

        if not image_files:
            logger.warning("No image files found in database")
            return

        logger.info(f"Starting to index {len(image_files)} images...")

        indexed_count = 0
        failed_count = 0

        # 批处理图片
        for i in range(0, len(image_files), batch_size):
            batch = image_files[i:i + batch_size]

            for file_info in batch:
                file_id = file_info['id']
                file_path = file_info['path']

                # 检查是否已有嵌入
                if self.db.has_embedding(file_id, 'clip'):
                    indexed_count += 1
                    if progress_callback:
                        progress_callback(indexed_count + failed_count, len(image_files))
                    continue

                try:
                    # 检查文件是否存在
                    if not Path(file_path).exists():
                        logger.warning(f"File not found: {file_path}")
                        failed_count += 1
                        continue

                    # 生成嵌入
                    embedding = self.clip_model.encode_image(file_path)

                    # 保存到数据库
                    self.db.add_embedding(file_id, 'clip', embedding[0])

                    indexed_count += 1

                    # 定期记录进度
                    if indexed_count % 50 == 0:
                        logger.info(f"Indexed {indexed_count}/{len(image_files)} images...")

                except Exception as e:
                    logger.error(f"Failed to index {file_path}: {e}")
                    failed_count += 1

                # 更新进度
                if progress_callback:
                    progress_callback(indexed_count + failed_count, len(image_files))

        logger.info(f"Indexing completed: {indexed_count} succeeded, {failed_count} failed")

        # 重建FAISS索引
        self.build_faiss_index(force_rebuild=True)

    def get_index_stats(self) -> Dict:
        """
        获取索引统计信息

        Returns:
            统计信息字典
        """
        return {
            'total_vectors': self.faiss_index.ntotal if self.faiss_index else 0,
            'embedding_dim': self.embedding_dim,
            'clip_loaded': self.clip_model is not None
        }


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Testing Image Search Engine...")

    # 创建数据库和搜索引擎
    db = Database("data/index.db")
    search_engine = ImageSearchEngine(db)

    # 测试文搜图
    print("\n=== Testing Text-to-Image Search ===")
    results = search_engine.search_by_text("a cat", top_k=5)
    print(f"Found {len(results)} results")
    for result in results:
        print(f"  - {result['filename']} (score: {result['score']:.3f})")

    print("\nImage search engine test completed!")
