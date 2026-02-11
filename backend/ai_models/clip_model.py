"""
CLIP Model Module - CLIP模型封装
使用CLIP实现文本和图像的向量编码
"""

import torch
import numpy as np
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
from typing import Union, List
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class CLIPModelWrapper:
    """CLIP模型封装类"""

    def __init__(
        self,
        model_name: str = "openai/clip-vit-base-patch32",
        device: str = None
    ):
        """
        初始化CLIP模型

        Args:
            model_name: 模型名称
            device: 设备 ('cuda' 或 'cpu')
        """
        self.model_name = model_name
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.processor = None
        self.embedding_dim = 512  # CLIP ViT-B/32 的嵌入维度

        logger.info(f"Initializing CLIP model: {model_name}")
        logger.info(f"Using device: {self.device}")

    def load(self):
        """加载模型和处理器"""
        try:
            logger.info("Loading CLIP model and processor...")

            # 加载处理器
            self.processor = CLIPProcessor.from_pretrained(self.model_name)

            # 加载模型
            self.model = CLIPModel.from_pretrained(self.model_name)
            self.model.to(self.device)
            self.model.eval()  # 设置为评估模式

            logger.info("CLIP model loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load CLIP model: {e}")
            return False

    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self.model is not None and self.processor is not None

    def encode_text(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        编码文本为向量

        Args:
            text: 单个文本或文本列表

        Returns:
            嵌入向量 (shape: [N, embedding_dim])
        """
        if not self.is_loaded():
            raise RuntimeError("Model not loaded. Call load() first.")

        # 确保是列表格式
        if isinstance(text, str):
            text = [text]

        try:
            # 处理文本
            inputs = self.processor(
                text=text,
                return_tensors="pt",
                padding=True,
                truncation=True
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # 获取文本特征
            with torch.no_grad():
                text_features = self.model.get_text_features(**inputs)

            # 归一化
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)

            # 转换为numpy数组
            embeddings = text_features.cpu().numpy()
            return embeddings

        except Exception as e:
            logger.error(f"Failed to encode text: {e}")
            raise

    def encode_image(self, image: Union[str, Image.Image, List]) -> np.ndarray:
        """
        编码图像为向量

        Args:
            image: 图像路径、PIL Image对象或它们的列表

        Returns:
            嵌入向量 (shape: [N, embedding_dim])
        """
        if not self.is_loaded():
            raise RuntimeError("Model not loaded. Call load() first.")

        # 处理输入
        if isinstance(image, str):
            image = [Image.open(image).convert('RGB')]
        elif isinstance(image, Image.Image):
            image = [image.convert('RGB')]
        elif isinstance(image, list):
            processed_images = []
            for img in image:
                if isinstance(img, str):
                    processed_images.append(Image.open(img).convert('RGB'))
                elif isinstance(img, Image.Image):
                    processed_images.append(img.convert('RGB'))
                else:
                    raise ValueError(f"Unsupported image type: {type(img)}")
            image = processed_images
        else:
            raise ValueError(f"Unsupported image type: {type(image)}")

        try:
            # 处理图像
            inputs = self.processor(
                images=image,
                return_tensors="pt"
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # 获取图像特征
            with torch.no_grad():
                image_features = self.model.get_image_features(**inputs)

            # 归一化
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)

            # 转换为numpy数组
            embeddings = image_features.cpu().numpy()
            return embeddings

        except Exception as e:
            logger.error(f"Failed to encode image: {e}")
            raise

    def compute_similarity(
        self,
        embeddings1: np.ndarray,
        embeddings2: np.ndarray
    ) -> np.ndarray:
        """
        计算两组嵌入向量之间的余弦相似度

        Args:
            embeddings1: 第一组嵌入 (shape: [N, embedding_dim])
            embeddings2: 第二组嵌入 (shape: [M, embedding_dim])

        Returns:
            相似度矩阵 (shape: [N, M])
        """
        # 归一化（如果还没有归一化）
        embeddings1_norm = embeddings1 / (np.linalg.norm(embeddings1, axis=1, keepdims=True) + 1e-8)
        embeddings2_norm = embeddings2 / (np.linalg.norm(embeddings2, axis=1, keepdims=True) + 1e-8)

        # 计算余弦相似度
        similarity = np.dot(embeddings1_norm, embeddings2_norm.T)
        return similarity

    def search_similar(
        self,
        query_embedding: np.ndarray,
        database_embeddings: np.ndarray,
        top_k: int = 20
    ) -> List[tuple]:
        """
        在数据库中搜索最相似的向量

        Args:
            query_embedding: 查询向量 (shape: [1, embedding_dim])
            database_embeddings: 数据库向量 (shape: [N, embedding_dim])
            top_k: 返回前k个结果

        Returns:
            (索引, 相似度分数)的列表
        """
        # 计算相似度
        similarities = self.compute_similarity(query_embedding, database_embeddings)[0]

        # 获取top-k索引
        top_indices = np.argsort(similarities)[::-1][:top_k]
        top_scores = similarities[top_indices]

        results = [(int(idx), float(score)) for idx, score in zip(top_indices, top_scores)]
        return results

    def get_model_info(self) -> dict:
        """获取模型信息"""
        return {
            "model_name": self.model_name,
            "device": self.device,
            "embedding_dim": self.embedding_dim,
            "is_loaded": self.is_loaded()
        }


# 全局CLIP模型实例（单例模式）
_clip_instance = None


def get_clip_model() -> CLIPModelWrapper:
    """
    获取全局CLIP模型实例（单例）

    Returns:
        CLIP模型实例
    """
    global _clip_instance
    if _clip_instance is None:
        _clip_instance = CLIPModelWrapper()
        _clip_instance.load()
    return _clip_instance


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Testing CLIP Model...")

    # 创建模型实例
    clip = CLIPModelWrapper()
    clip.load()

    # 测试文本编码
    print("\n=== Testing Text Encoding ===")
    text_queries = ["a cat", "a dog", "a sunset"]
    text_embeddings = clip.encode_text(text_queries)
    print(f"Text embeddings shape: {text_embeddings.shape}")

    # 测试文本相似度
    similarity = clip.compute_similarity(
        text_embeddings[:1],  # "a cat"
        text_embeddings[1:]   # "a dog", "a sunset"
    )
    print(f"Similarity between 'a cat' and ['a dog', 'a sunset']: {similarity[0]}")

    print("\nCLIP model test completed!")
