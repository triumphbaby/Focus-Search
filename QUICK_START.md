# Focus-NAS 快速开始指南

## 🚀 5分钟快速上手

### 前置要求
- ✅ Python 3.9+
- ✅ Node.js 18+
- ✅ Windows 10/11
- ✅ 8GB+ RAM

---

## 步骤1: 安装依赖

### 后端依赖
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**预计时间**: 2-3分钟

### 前端依赖
```bash
cd frontend
npm install
```

**预计时间**: 1-2分钟

---

## 步骤2: 启动应用

### 方法A: 使用快捷脚本（推荐）

双击运行：
1. `start_backend.bat` - 启动后端
2. `start_frontend.bat` - 启动前端

### 方法B: 手动启动

**终端1 - 后端**:
```bash
cd backend
python main.py
```
看到 `Application startup complete` 表示成功

**终端2 - 前端**:
```bash
cd frontend
npm run dev
```
Electron窗口会自动打开

---

## 步骤3: 建立索引

### 3.1 扫描文件

1. 在应用中点击 **"📁 管理索引"**
2. 输入要扫描的目录，例如：
   ```
   C:\Users\YourName\Pictures
   ```
3. 点击 **"开始扫描"**
4. 等待进度条完成

**预计时间**: 100张图片约10-30秒

### 3.2 生成AI索引

⚠️ **重要**: 必须完成此步骤才能使用AI搜索功能

**方法1: 使用curl（推荐）**
```bash
curl -X POST http://127.0.0.1:8765/api/index/images
```

**方法2: 使用浏览器**
打开: http://127.0.0.1:8765/api/index/images

**预计时间**:
- 100张图片: 2-3分钟（CPU）
- 使用GPU可加速10倍

💡 **提示**: 查看后端终端窗口可看到索引进度

---

## 步骤4: 开始搜索！

### 文件名搜索
1. 选择 **"文件名搜索"** 模式
2. 输入关键词，如 "test"
3. 点击 **"搜索"**

### 文搜图 (Text → Image)
1. 选择 **"文搜图"** 模式
2. 输入描述，如：
   - "猫" / "cat"
   - "日落" / "sunset"
   - "汽车" / "car"
3. 点击 **"搜索"**

### 图搜图 (Image → Image)
1. 选择 **"图搜图"** 模式
2. 点击或拖放图片到上传区域
3. 点击 **"搜索"**

---

## 🎉 成功！

现在您可以：
- ✅ 搜索本地文件
- ✅ 使用自然语言找图片
- ✅ 以图搜图

---

## 📊 验证安装

运行测试脚本验证所有功能：
```bash
cd backend
python test_api.py
```

---

## ❓ 常见问题

### Q1: CLIP模型下载很慢怎么办？
**A**: 首次运行会下载约600MB的模型文件
- 耐心等待（通常3-10分钟）
- 确保网络连接正常
- 可以使用代理加速

### Q2: 搜索返回空结果？
**A**: 检查以下几点：
1. 是否完成了文件扫描？
2. 是否生成了AI索引？（步骤3.2）
3. 查询词是否准确？

### Q3: 后端启动失败？
**A**: 常见原因：
- Python版本太低（需要3.9+）
- 依赖安装不完整
- 8765端口被占用

**解决方案**:
```bash
# 重新安装依赖
pip install -r requirements.txt --force-reinstall

# 检查端口占用
netstat -ano | findstr :8765
```

### Q4: 前端窗口不显示？
**A**: 检查：
1. 后端是否正在运行？
2. 浏览器访问 http://127.0.0.1:8765/health
3. 查看前端控制台错误（F12）

---

## 🔥 性能提示

### 加速AI索引（使用GPU）
如果有NVIDIA显卡，安装GPU版本的PyTorch：
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```
**速度提升**: 10-20倍！

### 优化扫描速度
- 首次扫描建议从小目录开始（<500文件）
- 避免扫描系统目录
- 排除不需要的文件类型

### 内存优化
- 如果内存有限，可以分批扫描
- 关闭不用的程序释放内存

---

## 📚 下一步

- 📖 阅读 [DEVELOPMENT.md](DEVELOPMENT.md) 了解详细功能
- 🔍 查看 [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) 了解技术细节
- 🐛 遇到问题查看 [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)

---

## 💡 使用技巧

### 文搜图技巧
- 使用简单、具体的词语
- 支持中英文
- 可以描述物体、场景、颜色等
- 例如："红色汽车"、"海边日落"、"猫咪"

### 图搜图技巧
- 上传清晰的图片效果更好
- 支持的格式：JPG, PNG, GIF
- 图片不需要太大（会自动缩放）

### 文件名搜索技巧
- 支持部分匹配
- 不区分大小写
- 可以搜索文件扩展名（如".jpg"）

---

## ⚡ 快捷键（计划中）

未来版本将支持：
- `Ctrl + Space` - 全局唤醒
- `Ctrl + F` - 聚焦搜索框
- `Enter` - 执行搜索
- `ESC` - 取消/关闭

---

**享受使用Focus-NAS！** 🎊

如有问题或建议，欢迎反馈！
