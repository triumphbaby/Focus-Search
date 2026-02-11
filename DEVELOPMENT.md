# Focus-NAS 开发指南

## 项目状态

当前已完成：
- ✅ Day 1-2: 项目基础搭建
- ✅ Day 3-4: 文件索引系统
- ✅ Day 5-6: CLIP模型集成与图像搜索
- ⏳ Day 7: 搜索功能完整实现（进行中）
- ⏳ Day 8: UI优化与测试（待开始）

## 开发环境配置

### 后端（Python）

1. **创建虚拟环境**
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **启动后端服务**
```bash
python main.py
```

后端将在 http://127.0.0.1:8765 运行

### 前端（Electron + Vue.js）

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **启动开发服务器**
```bash
npm run dev
```

这将同时启动：
- Vite开发服务器 (http://localhost:3000)
- Electron应用

## 快速启动

### Windows
使用提供的批处理文件：
- `start_backend.bat` - 启动后端服务
- `start_frontend.bat` - 启动前端应用

## API端点文档

### 健康检查
```
GET /health
Response: {"status": "healthy"}
```

### 文件扫描
```
POST /api/scan/start
Body: {
  "paths": ["C:\\Users\\YourName\\Desktop"],
  "file_types": ["jpg", "png", "gif", "txt", "pdf"]
}
Response: {
  "task_id": "uuid",
  "status": "started",
  "paths": [...]
}
```

### 获取扫描状态
```
GET /api/scan/status/{task_id}
Response: {
  "task_id": "uuid",
  "status": "completed",
  "progress": 100,
  "files_scanned": 150,
  "files_indexed": 150
}
```

### 文件名搜索
```
POST /api/search/text
Body: {
  "query": "test",
  "search_type": "text",
  "limit": 20
}
```

### 文搜图（Text → Image）
```
POST /api/search/text
Body: {
  "query": "cat",
  "search_type": "text_to_image",
  "limit": 20
}
```

### 图搜图（Image → Image）
```
POST /api/search/image
Form Data:
  - file: <image file>
  - limit: 20
```

### 生成图像嵌入
```
POST /api/index/images
Response: {
  "status": "started",
  "message": "Image indexing started in background"
}
```

### 获取统计信息
```
GET /api/stats
Response: {
  "total_files": 150,
  "total_images": 100,
  "total_documents": 50,
  "index_size": "5.23 MB",
  "last_scan": "2026-02-11T10:30:00",
  "total_vectors": 100,
  "embedding_dim": 512,
  "clip_loaded": true
}
```

## 使用流程

### 1. 首次使用 - 建立索引

1. 启动后端服务：`python backend/main.py`
2. 启动前端应用：`npm run dev` (在frontend目录)
3. 在应用中点击"管理索引"
4. 输入要扫描的目录路径，例如：`C:\Users\YourName\Pictures`
5. 点击"开始扫描"
6. 等待扫描完成（进度条会显示）

### 2. 生成CLIP嵌入（用于AI搜索）

扫描完成后，需要为图片生成CLIP嵌入向量：

**方法1：通过前端（待实现）**
- 在设置中点击"生成AI索引"

**方法2：通过API**
```bash
curl -X POST http://127.0.0.1:8765/api/index/images
```

⚠️ **注意**：首次运行时，CLIP模型会自动下载（约600MB），请确保网络连接正常。

### 3. 开始搜索

**文件名搜索**：
- 选择"文件名搜索"模式
- 输入文件名关键词
- 点击"搜索"

**文搜图**：
- 选择"文搜图"模式
- 输入描述，如："猫"、"日落"、"汽车"
- 点击"搜索"

**图搜图**：
- 选择"图搜图"模式
- 上传或拖放查询图片
- 点击"搜索"

## 项目结构

```
Focus-NAS/
├── backend/
│   ├── main.py                    # FastAPI服务器入口
│   ├── indexer/
│   │   ├── database.py            # SQLite数据库管理
│   │   ├── file_scanner.py        # 文件扫描器
│   │   └── metadata_extractor.py  # 元数据提取
│   ├── search/
│   │   └── image_search.py        # 图像搜索引擎
│   ├── ai_models/
│   │   └── clip_model.py          # CLIP模型封装
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── main.js                # Electron主进程
│   │   ├── preload.js             # 安全桥接
│   │   └── renderer/
│   │       ├── index.html         # 主界面
│   │       ├── app.js             # Vue应用
│   │       └── styles/main.css    # 样式
│   └── package.json
├── config/                        # 配置文件
├── data/                          # 数据目录（索引数据库、模型等）
└── README.md
```

## 数据库结构

### files表
- `id`: 文件ID（主键）
- `path`: 文件路径（唯一）
- `filename`: 文件名
- `filetype`: 文件类型
- `size`: 文件大小
- `created_at`: 创建时间
- `modified_at`: 修改时间
- `indexed_at`: 索引时间
- `metadata`: JSON格式的额外元数据

### embeddings表
- `id`: 嵌入ID（主键）
- `file_id`: 关联的文件ID
- `embedding_type`: 嵌入类型（'clip'）
- `embedding`: 序列化的numpy数组
- `created_at`: 创建时间

### text_content表
- `id`: 内容ID（主键）
- `file_id`: 关联的文件ID
- `content`: 文本内容
- `created_at`: 创建时间

## 常见问题

### 1. CLIP模型下载失败
**原因**：网络问题或HuggingFace访问受限

**解决方案**：
- 检查网络连接
- 使用代理
- 或手动下载模型文件到 `data/models/` 目录

### 2. 图像搜索返回空结果
**原因**：可能还没有生成CLIP嵌入

**解决方案**：
1. 检查后端日志，确认CLIP模型已加载
2. 调用 `/api/index/images` 端点生成嵌入
3. 等待索引完成后再次搜索

### 3. Electron窗口无法显示
**原因**：后端服务未启动或端口冲突

**解决方案**：
1. 确保后端服务已启动（http://127.0.0.1:8765）
2. 检查8765端口是否被占用
3. 查看Electron控制台错误信息

## 性能优化建议

### 索引性能
- 首次扫描大量文件（>1000）时，建议分批进行
- CLIP嵌入生成较慢，约1-2秒/图片（CPU）
- 使用GPU可显著加速（需安装`torch-cuda`）

### 搜索性能
- FAISS索引在内存中，搜索速度快（<100ms）
- 文件名搜索使用SQLite索引，速度很快
- 建议索引文件数<10000时使用

## 下一步开发计划

### Day 7（当前）
- ✅ 完善前后端集成
- ⏳ 添加搜索结果预览
- ⏳ 实现文件打开功能
- ⏳ 优化搜索体验

### Day 8
- 美化UI界面
- 添加加载动画
- 错误处理和提示
- 性能测试和优化
- 编写用户文档

## 贡献指南

欢迎提交Issue和Pull Request！

## 许可证

MIT License
