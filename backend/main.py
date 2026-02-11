"""
Focus-NAS Backend - FastAPI Server
主服务器入口，提供REST API接口
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import logging
import uuid
from pathlib import Path

# 导入自定义模块
from indexer.database import Database
from indexer.file_scanner import FileScanner
from indexer.metadata_extractor import MetadataExtractor
from search.image_search import ImageSearchEngine

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局实例
db = Database("data/index.db")
scanner = FileScanner()
image_search = ImageSearchEngine(db)

# 扫描任务状态跟踪
scan_tasks = {}

# 启动时初始化
@app.on_event("startup")
async def startup_event():
    """应用启动时执行"""
    logger.info("Initializing image search engine...")
    # 构建FAISS索引
    image_search.build_faiss_index()
    logger.info("Image search engine ready")

# 创建FastAPI应用
app = FastAPI(
    title="Focus-NAS API",
    description="AI Native Local Search API",
    version="0.1.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ 数据模型 ============

class ScanRequest(BaseModel):
    """扫描请求"""
    paths: List[str]
    file_types: Optional[List[str]] = ["jpg", "png", "gif", "txt", "pdf", "docx"]

class SearchRequest(BaseModel):
    """搜索请求"""
    query: str
    search_type: str = "text"  # text, image, hybrid
    limit: int = 20

class SearchResult(BaseModel):
    """搜索结果"""
    file_path: str
    filename: str
    file_type: str
    score: float
    thumbnail: Optional[str] = None

# ============ API端点 ============

@app.get("/")
async def root():
    """根路径 - 健康检查"""
    return {
        "status": "online",
        "service": "Focus-NAS API",
        "version": "0.1.0"
    }

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy"}

@app.post("/api/scan/start")
async def start_scan(request: ScanRequest):
    """
    启动文件扫描

    Args:
        request: 包含扫描路径和文件类型的请求

    Returns:
        扫描任务ID和状态
    """
    try:
        task_id = str(uuid.uuid4())
        logger.info(f"Starting scan task {task_id} for paths: {request.paths}")

        # 初始化任务状态
        scan_tasks[task_id] = {
            "status": "running",
            "progress": 0,
            "files_scanned": 0,
            "files_indexed": 0
        }

        # 定义进度回调
        def progress_callback(current, total):
            scan_tasks[task_id]["progress"] = int((current / max(total, 1)) * 100)
            scan_tasks[task_id]["files_scanned"] = current

        # 定义完成回调
        def scan_complete(files):
            logger.info(f"Scan completed: {len(files)} files found")
            scan_tasks[task_id]["files_scanned"] = len(files)

            # 索引文件到数据库
            indexed_count = 0
            for file_info in files:
                try:
                    # 添加文件到数据库
                    file_id = db.add_file(
                        path=file_info['path'],
                        filename=file_info['filename'],
                        filetype=file_info['filetype'],
                        size=file_info['size'],
                        created_at=file_info['created_at'],
                        modified_at=file_info['modified_at']
                    )

                    # 提取并保存元数据
                    metadata = MetadataExtractor.extract_metadata(
                        file_info['path'],
                        file_info['filetype']
                    )

                    # 提取文本内容（如果是文本文件）
                    content = MetadataExtractor.extract_content(
                        file_info['path'],
                        file_info['filetype']
                    )
                    if content:
                        db.add_text_content(file_id, content)

                    indexed_count += 1
                except Exception as e:
                    logger.error(f"Failed to index file {file_info['path']}: {e}")

            scan_tasks[task_id]["files_indexed"] = indexed_count
            scan_tasks[task_id]["status"] = "completed"
            scan_tasks[task_id]["progress"] = 100
            logger.info(f"Indexing completed: {indexed_count} files indexed")

        # 异步扫描
        scanner.scan_async(request.paths, scan_complete, progress_callback)

        return {
            "task_id": task_id,
            "status": "started",
            "paths": request.paths
        }
    except Exception as e:
        logger.error(f"Scan error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/scan/status/{task_id}")
async def get_scan_status(task_id: str):
    """
    获取扫描任务状态

    Args:
        task_id: 任务ID

    Returns:
        任务状态和进度
    """
    if task_id not in scan_tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    task = scan_tasks[task_id]
    return {
        "task_id": task_id,
        "status": task["status"],
        "progress": task["progress"],
        "files_scanned": task["files_scanned"],
        "files_indexed": task.get("files_indexed", 0)
    }

@app.post("/api/search/text")
async def search_by_text(request: SearchRequest):
    """
    文本搜索（文件名搜索或文搜图）

    Args:
        request: 搜索请求

    Returns:
        搜索结果列表
    """
    try:
        logger.info(f"Text search: {request.query} (type: {request.search_type})")

        if request.search_type == "text":
            # 文件名搜索
            files = db.search_files_by_name(request.query, limit=request.limit)
            results = []
            for file in files:
                results.append({
                    "file_path": file['path'],
                    "filename": file['filename'],
                    "file_type": file['filetype'],
                    "score": 1.0  # 文件名搜索没有相似度评分
                })
            return {
                "query": request.query,
                "results": results,
                "count": len(results)
            }

        elif request.search_type == "text_to_image":
            # 文搜图（使用CLIP模型）
            results = image_search.search_by_text(
                query_text=request.query,
                top_k=request.limit,
                threshold=0.2
            )
            return {
                "query": request.query,
                "results": results,
                "count": len(results)
            }

        else:
            raise HTTPException(status_code=400, detail="Invalid search type")

    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search/image")
async def search_by_image(file: UploadFile = File(...), limit: int = 20):
    """
    图片搜索（图搜图）

    Args:
        file: 上传的图片文件
        limit: 返回结果数量限制

    Returns:
        搜索结果列表
    """
    import tempfile
    import os

    temp_path = None
    try:
        logger.info(f"Image search: {file.filename}")

        # 保存上传的图片到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name

        # 使用图像搜索引擎
        results = image_search.search_by_image(
            query_image_path=temp_path,
            top_k=limit,
            threshold=0.3
        )

        return {
            "query_image": file.filename,
            "results": results,
            "count": len(results)
        }

    except Exception as e:
        logger.error(f"Image search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        # 删除临时文件
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass

@app.post("/api/index/images")
async def index_images():
    """
    为所有图片生成CLIP嵌入向量

    Returns:
        索引任务状态
    """
    try:
        logger.info("Starting image indexing...")

        # 在后台线程中执行索引
        import threading

        def index_worker():
            try:
                image_search.index_images(
                    batch_size=32,
                    progress_callback=lambda current, total: logger.info(f"Indexing progress: {current}/{total}")
                )
                logger.info("Image indexing completed")
            except Exception as e:
                logger.error(f"Image indexing failed: {e}")

        thread = threading.Thread(target=index_worker, daemon=True)
        thread.start()

        return {
            "status": "started",
            "message": "Image indexing started in background"
        }

    except Exception as e:
        logger.error(f"Failed to start image indexing: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats")
async def get_stats():
    """
    获取统计信息

    Returns:
        索引文件数量、存储空间等统计信息
    """
    try:
        stats = db.get_stats()
        # 添加图像搜索引擎统计
        index_stats = image_search.get_index_stats()
        stats.update(index_stats)
        return stats
    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        return {
            "total_files": 0,
            "total_images": 0,
            "total_documents": 0,
            "index_size": "0 MB",
            "last_scan": None,
            "total_vectors": 0
        }

# ============ 启动服务器 ============

if __name__ == "__main__":
    logger.info("Starting Focus-NAS Backend Server...")
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8765,
        reload=True,  # 开发模式自动重载
        log_level="info"
    )
