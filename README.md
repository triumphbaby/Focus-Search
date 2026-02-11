# Focus-NAS - AI Native Local Search

一个基于AI的本地文件智能搜索软件，支持多模态搜索（文搜图、图搜图、文搜视频等）。

## 功能特性

- **多模态搜索**
  - 文本搜索图片（Text → Image）
  - 图片搜索图片（Image → Image）
  - 文本搜索视频（Text → Video）
  - 图片搜索视频（Image → Video）
  - 文档内容搜索
  - 文件名快速搜索

- **智能索引**
  - 自动扫描用户文件夹、桌面、下载等常用位置
  - 实时文件监控
  - 智能增量索引

- **本地AI驱动**
  - 使用CLIP模型实现语义理解
  - 完全本地化，保护隐私
  - 可选云端API增强

## 技术栈

**前端**
- Electron 28+
- Vue.js 3
- Vite
- Tailwind CSS

**后端**
- Python 3.9+
- FastAPI
- SQLite
- CLIP (openai/clip-vit-base-patch32)
- FAISS (向量相似度搜索)

## 开发环境要求

- Node.js 18+
- Python 3.9+
- Windows 10/11
- 8GB+ RAM（推荐16GB）

## 快速开始

### 安装依赖

**前端**
```bash
cd frontend
npm install
```

**后端**
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 运行项目

**启动后端服务**
```bash
cd backend
python main.py
```

**启动前端应用**
```bash
cd frontend
npm run dev
```

## 项目结构

```
Focus-NAS/
├── frontend/              # Electron前端
│   ├── src/
│   │   ├── main.js       # Electron主进程
│   │   ├── renderer/     # 渲染进程
│   │   └── preload.js    # 安全桥接
│   └── package.json
├── backend/              # Python后端
│   ├── main.py          # FastAPI服务器
│   ├── indexer/         # 文件索引模块
│   ├── search/          # 搜索引擎模块
│   ├── ai_models/       # AI模型管理
│   └── executor/        # 指令执行器
├── config/              # 配置文件
├── data/               # 数据目录
└── README.md
```

## MVP功能路线图

- [x] Day 1-2: 项目基础搭建
- [ ] Day 3-4: 文件索引系统
- [ ] Day 5-6: CLIP模型集成与图像搜索
- [ ] Day 7: 搜索功能实现
- [ ] Day 8: UI优化与测试

## License

MIT
