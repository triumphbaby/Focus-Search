"""
Database Module - 索引数据库管理
使用SQLite存储文件元数据和嵌入向量
"""

import sqlite3
import json
import pickle
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class Database:
    """文件索引数据库"""

    def __init__(self, db_path: str = "data/index.db"):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self.initialize()

    def initialize(self):
        """初始化数据库，创建表结构"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # 返回字典格式结果
        cursor = self.conn.cursor()

        # 创建files表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                filetype TEXT NOT NULL,
                size INTEGER,
                created_at TIMESTAMP,
                modified_at TIMESTAMP,
                indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)

        # 创建embeddings表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER NOT NULL,
                embedding_type TEXT NOT NULL,
                embedding BLOB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(file_id) REFERENCES files(id) ON DELETE CASCADE
            )
        """)

        # 创建text_content表（用于全文搜索）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS text_content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER NOT NULL,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(file_id) REFERENCES files(id) ON DELETE CASCADE
            )
        """)

        # 创建索引以优化查询
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_files_path ON files(path)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_files_filetype ON files(filetype)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_embeddings_file_id ON embeddings(file_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_embeddings_type ON embeddings(embedding_type)
        """)

        self.conn.commit()
        logger.info(f"Database initialized at {self.db_path}")

    def add_file(
        self,
        path: str,
        filename: str,
        filetype: str,
        size: int,
        created_at: datetime,
        modified_at: datetime,
        metadata: Optional[Dict] = None
    ) -> int:
        """
        添加文件记录

        Args:
            path: 文件路径
            filename: 文件名
            filetype: 文件类型
            size: 文件大小（字节）
            created_at: 创建时间
            modified_at: 修改时间
            metadata: 额外元数据

        Returns:
            文件ID
        """
        cursor = self.conn.cursor()
        metadata_json = json.dumps(metadata) if metadata else None

        try:
            cursor.execute("""
                INSERT INTO files (path, filename, filetype, size, created_at, modified_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (path, filename, filetype, size, created_at, modified_at, metadata_json))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # 文件已存在，更新记录
            cursor.execute("""
                UPDATE files
                SET filename=?, filetype=?, size=?, modified_at=?, metadata=?, indexed_at=CURRENT_TIMESTAMP
                WHERE path=?
            """, (filename, filetype, size, modified_at, metadata_json, path))
            self.conn.commit()
            cursor.execute("SELECT id FROM files WHERE path=?", (path,))
            return cursor.fetchone()[0]

    def get_file_by_path(self, path: str) -> Optional[Dict]:
        """
        根据路径获取文件记录

        Args:
            path: 文件路径

        Returns:
            文件记录字典
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE path=?", (path,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_file_by_id(self, file_id: int) -> Optional[Dict]:
        """
        根据ID获取文件记录

        Args:
            file_id: 文件ID

        Returns:
            文件记录字典
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE id=?", (file_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def search_files_by_name(self, query: str, limit: int = 20) -> List[Dict]:
        """
        根据文件名搜索文件

        Args:
            query: 搜索关键词
            limit: 结果数量限制

        Returns:
            文件记录列表
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM files
            WHERE filename LIKE ? OR path LIKE ?
            ORDER BY modified_at DESC
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", limit))
        return [dict(row) for row in cursor.fetchall()]

    def get_files_by_type(self, filetype: str, limit: int = 100) -> List[Dict]:
        """
        获取指定类型的文件

        Args:
            filetype: 文件类型（如'jpg', 'png'）
            limit: 结果数量限制

        Returns:
            文件记录列表
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM files
            WHERE filetype=?
            ORDER BY indexed_at DESC
            LIMIT ?
        """, (filetype, limit))
        return [dict(row) for row in cursor.fetchall()]

    def get_all_image_files(self) -> List[Dict]:
        """
        获取所有图片文件

        Returns:
            图片文件列表
        """
        image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']
        cursor = self.conn.cursor()
        placeholders = ','.join('?' * len(image_extensions))
        cursor.execute(f"""
            SELECT * FROM files
            WHERE filetype IN ({placeholders})
            ORDER BY indexed_at ASC
        """, image_extensions)
        return [dict(row) for row in cursor.fetchall()]

    def add_embedding(
        self,
        file_id: int,
        embedding_type: str,
        embedding: np.ndarray
    ) -> int:
        """
        添加嵌入向量

        Args:
            file_id: 文件ID
            embedding_type: 嵌入类型（如'clip', 'text'）
            embedding: 嵌入向量（numpy数组）

        Returns:
            嵌入ID
        """
        cursor = self.conn.cursor()
        embedding_blob = pickle.dumps(embedding)

        cursor.execute("""
            INSERT INTO embeddings (file_id, embedding_type, embedding)
            VALUES (?, ?, ?)
        """, (file_id, embedding_type, embedding_blob))
        self.conn.commit()
        return cursor.lastrowid

    def get_embeddings_by_type(self, embedding_type: str) -> List[Tuple[int, np.ndarray]]:
        """
        获取指定类型的所有嵌入向量

        Args:
            embedding_type: 嵌入类型

        Returns:
            (file_id, embedding)元组列表
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT file_id, embedding FROM embeddings
            WHERE embedding_type=?
        """, (embedding_type,))

        results = []
        for row in cursor.fetchall():
            file_id = row[0]
            embedding = pickle.loads(row[1])
            results.append((file_id, embedding))
        return results

    def has_embedding(self, file_id: int, embedding_type: str) -> bool:
        """
        检查文件是否已有嵌入向量

        Args:
            file_id: 文件ID
            embedding_type: 嵌入类型

        Returns:
            是否存在
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM embeddings
            WHERE file_id=? AND embedding_type=?
        """, (file_id, embedding_type))
        count = cursor.fetchone()[0]
        return count > 0

    def add_text_content(self, file_id: int, content: str) -> int:
        """
        添加文本内容

        Args:
            file_id: 文件ID
            content: 文本内容

        Returns:
            内容ID
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO text_content (file_id, content)
            VALUES (?, ?)
        """, (file_id, content))
        self.conn.commit()
        return cursor.lastrowid

    def get_text_content(self, file_id: int) -> Optional[str]:
        """
        获取文本内容

        Args:
            file_id: 文件ID

        Returns:
            文本内容
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT content FROM text_content WHERE file_id=?
        """, (file_id,))
        row = cursor.fetchone()
        return row[0] if row else None

    def get_stats(self) -> Dict:
        """
        获取统计信息

        Returns:
            统计信息字典
        """
        cursor = self.conn.cursor()

        # 总文件数
        cursor.execute("SELECT COUNT(*) FROM files")
        total_files = cursor.fetchone()[0]

        # 图片数量
        image_extensions = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']
        placeholders = ','.join('?' * len(image_extensions))
        cursor.execute(f"SELECT COUNT(*) FROM files WHERE filetype IN ({placeholders})", image_extensions)
        total_images = cursor.fetchone()[0]

        # 文档数量
        doc_extensions = ['txt', 'pdf', 'docx', 'doc']
        placeholders = ','.join('?' * len(doc_extensions))
        cursor.execute(f"SELECT COUNT(*) FROM files WHERE filetype IN ({placeholders})", doc_extensions)
        total_documents = cursor.fetchone()[0]

        # 最后扫描时间
        cursor.execute("SELECT MAX(indexed_at) FROM files")
        last_scan = cursor.fetchone()[0]

        # 数据库大小
        import os
        db_size = os.path.getsize(self.db_path) if self.db_path.exists() else 0
        db_size_mb = db_size / (1024 * 1024)

        return {
            "total_files": total_files,
            "total_images": total_images,
            "total_documents": total_documents,
            "last_scan": last_scan,
            "index_size": f"{db_size_mb:.2f} MB"
        }

    def delete_file(self, file_id: int):
        """
        删除文件记录（级联删除嵌入和内容）

        Args:
            file_id: 文件ID
        """
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM files WHERE id=?", (file_id,))
        self.conn.commit()

    def clear_all(self):
        """清空所有数据"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM text_content")
        cursor.execute("DELETE FROM embeddings")
        cursor.execute("DELETE FROM files")
        self.conn.commit()
        logger.info("Database cleared")

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

    def __del__(self):
        """析构函数，确保连接关闭"""
        self.close()
