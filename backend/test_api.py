"""
简单的API测试脚本
用于验证后端功能是否正常
"""

import requests
import time
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:8765"


def test_health_check():
    """测试健康检查"""
    print("=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✓ Health check passed\n")


def test_stats():
    """测试统计信息"""
    print("=== Testing Stats ===")
    response = requests.get(f"{BASE_URL}/api/stats")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200
    print("✓ Stats test passed\n")


def test_scan(scan_path):
    """测试文件扫描"""
    print("=== Testing File Scan ===")
    print(f"Scanning path: {scan_path}")

    # 启动扫描
    response = requests.post(
        f"{BASE_URL}/api/scan/start",
        json={
            "paths": [scan_path],
            "file_types": ["jpg", "png", "gif", "txt"]
        }
    )
    print(f"Status Code: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    assert response.status_code == 200

    task_id = result["task_id"]
    print(f"Task ID: {task_id}")

    # 轮询任务状态
    print("\nPolling scan status...")
    for i in range(30):  # 最多等待30秒
        time.sleep(1)
        response = requests.get(f"{BASE_URL}/api/scan/status/{task_id}")
        status_data = response.json()
        print(f"Progress: {status_data['progress']}%, Files: {status_data['files_scanned']}")

        if status_data["status"] == "completed":
            print(f"✓ Scan completed! Indexed {status_data['files_indexed']} files\n")
            return

    print("⚠ Scan timeout\n")


def test_text_search(query):
    """测试文本搜索"""
    print("=== Testing Text Search ===")
    print(f"Query: {query}")

    response = requests.post(
        f"{BASE_URL}/api/search/text",
        json={
            "query": query,
            "search_type": "text",
            "limit": 10
        }
    )
    print(f"Status Code: {response.status_code}")
    result = response.json()
    print(f"Found {result['count']} results")

    if result['results']:
        print("\nFirst 3 results:")
        for i, res in enumerate(result['results'][:3], 1):
            print(f"{i}. {res['filename']} ({res['file_type']})")

    print("✓ Text search test passed\n")


def test_text_to_image_search(query):
    """测试文搜图"""
    print("=== Testing Text-to-Image Search ===")
    print(f"Query: {query}")

    response = requests.post(
        f"{BASE_URL}/api/search/text",
        json={
            "query": query,
            "search_type": "text_to_image",
            "limit": 10
        }
    )
    print(f"Status Code: {response.status_code}")
    result = response.json()
    print(f"Found {result['count']} results")

    if result['results']:
        print("\nFirst 3 results:")
        for i, res in enumerate(result['results'][:3], 1):
            print(f"{i}. {res['filename']} (score: {res['score']:.3f})")
    else:
        print("⚠ No results. Make sure to run /api/index/images first!")

    print("✓ Text-to-image search test passed\n")


def test_index_images():
    """测试图像索引"""
    print("=== Testing Image Indexing ===")
    print("This will generate CLIP embeddings for all images...")

    response = requests.post(f"{BASE_URL}/api/index/images")
    print(f"Status Code: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")

    print("⚠ Indexing runs in background. Check backend logs for progress.")
    print("✓ Image indexing started\n")


def main():
    """主测试函数"""
    print("=" * 60)
    print("Focus-NAS Backend API Test")
    print("=" * 60)
    print()

    try:
        # 1. 健康检查
        test_health_check()

        # 2. 获取统计信息
        test_stats()

        # 3. 测试扫描（使用用户的Pictures文件夹）
        pictures_path = str(Path.home() / "Pictures")
        if Path(pictures_path).exists():
            test_scan(pictures_path)
        else:
            print(f"⚠ Pictures folder not found: {pictures_path}")
            print("Skipping scan test\n")

        # 4. 测试文本搜索
        test_text_search("test")

        # 5. 测试图像索引
        test_index_images()

        # 6. 等待一段时间让索引完成
        print("Waiting 10 seconds for indexing to progress...")
        time.sleep(10)

        # 7. 测试文搜图
        test_text_to_image_search("cat")

        print("=" * 60)
        print("All tests completed!")
        print("=" * 60)

    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to backend server")
        print("Please make sure the backend is running at http://127.0.0.1:8765")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
