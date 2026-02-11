/**
 * Vue 3 Application
 * 前端应用主逻辑
 */

import { createApp } from 'vue';
import axios from 'axios';

// 获取后端URL
let BACKEND_URL = 'http://127.0.0.1:8765';

if (window.electronAPI) {
  window.electronAPI.getBackendUrl().then(url => {
    BACKEND_URL = url;
  });
}

// 创建Vue应用
const app = createApp({
  data() {
    return {
      // 后端状态
      backendStatus: {
        connected: false,
        checking: false
      },

      // 搜索相关
      searchModes: [
        { value: 'text', label: '文件名搜索' },
        { value: 'text_to_image', label: '文搜图' },
        { value: 'image', label: '图搜图' }
      ],
      currentMode: 'text',
      searchQuery: '',
      queryImage: null,
      searchResults: [],
      isSearching: false,
      hasSearched: false,

      // 索引管理
      showIndexPanel: false,
      indexStats: {
        total_files: 0,
        total_images: 0,
        total_documents: 0
      },
      scanPath: '',
      scanProgress: 0,

      // 设置
      showSettings: false
    };
  },

  mounted() {
    console.log('Focus-NAS App Mounted');
    this.checkBackendConnection();
    this.loadIndexStats();

    // 定期检查后端连接
    setInterval(() => {
      this.checkBackendConnection();
    }, 5000);
  },

  methods: {
    /**
     * 检查后端连接状态
     */
    async checkBackendConnection() {
      if (this.backendStatus.checking) return;

      this.backendStatus.checking = true;
      try {
        const response = await axios.get(`${BACKEND_URL}/health`, {
          timeout: 2000
        });
        this.backendStatus.connected = response.data.status === 'healthy';
      } catch (error) {
        this.backendStatus.connected = false;
        console.error('Backend connection failed:', error);
      } finally {
        this.backendStatus.checking = false;
      }
    },

    /**
     * 获取搜索框占位符
     */
    getPlaceholder() {
      const placeholders = {
        'text': '输入文件名搜索...',
        'text_to_image': '输入描述搜索图片，如："猫"、"日落"...',
        'image': '上传或拖放图片进行搜索'
      };
      return placeholders[this.currentMode] || '搜索...';
    },

    /**
     * 执行搜索
     */
    async performSearch() {
      if (this.isSearching) return;

      // 验证输入
      if (this.currentMode !== 'image' && !this.searchQuery.trim()) {
        alert('请输入搜索内容');
        return;
      }

      if (this.currentMode === 'image' && !this.queryImage) {
        alert('请上传查询图片');
        return;
      }

      this.isSearching = true;
      this.hasSearched = true;

      try {
        let response;

        if (this.currentMode === 'image') {
          // 图搜图
          const formData = new FormData();
          const blob = await fetch(this.queryImage).then(r => r.blob());
          formData.append('file', blob, 'query.jpg');
          formData.append('limit', '20');

          response = await axios.post(`${BACKEND_URL}/api/search/image`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
          });
        } else {
          // 文本搜索或文搜图
          response = await axios.post(`${BACKEND_URL}/api/search/text`, {
            query: this.searchQuery,
            search_type: this.currentMode,
            limit: 20
          });
        }

        this.searchResults = response.data.results || [];
        console.log(`Found ${this.searchResults.length} results`);
      } catch (error) {
        console.error('Search error:', error);
        alert('搜索失败: ' + error.message);
      } finally {
        this.isSearching = false;
      }
    },

    /**
     * 处理图片选择
     */
    handleImageSelect(event) {
      const file = event.target.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = (e) => {
          this.queryImage = e.target.result;
        };
        reader.readAsDataURL(file);
      }
    },

    /**
     * 处理图片拖放
     */
    handleImageDrop(event) {
      const file = event.dataTransfer.files[0];
      if (file && file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = (e) => {
          this.queryImage = e.target.result;
        };
        reader.readAsDataURL(file);
      }
    },

    /**
     * 打开文件
     */
    openFile(filePath) {
      console.log('Opening file:', filePath);
      // TODO: 实现文件打开功能
      alert(`打开文件: ${filePath}`);
    },

    /**
     * 加载索引统计信息
     */
    async loadIndexStats() {
      try {
        const response = await axios.get(`${BACKEND_URL}/api/stats`);
        this.indexStats = response.data;
      } catch (error) {
        console.error('Failed to load index stats:', error);
      }
    },

    /**
     * 开始扫描
     */
    async startScan() {
      if (!this.scanPath) {
        alert('请输入要扫描的目录路径');
        return;
      }

      try {
        const response = await axios.post(`${BACKEND_URL}/api/scan/start`, {
          paths: [this.scanPath],
          file_types: ['jpg', 'png', 'gif', 'txt', 'pdf', 'docx']
        });

        console.log('Scan started:', response.data);
        this.scanProgress = 0;

        // 模拟进度更新（实际应通过WebSocket或轮询获取）
        const progressInterval = setInterval(() => {
          this.scanProgress += 10;
          if (this.scanProgress >= 100) {
            clearInterval(progressInterval);
            this.loadIndexStats();
          }
        }, 500);
      } catch (error) {
        console.error('Scan error:', error);
        alert('扫描失败: ' + error.message);
      }
    }
  }
});

// 挂载应用
app.mount('#app');

console.log('Vue app initialized');
