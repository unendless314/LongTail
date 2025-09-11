#!/bin/bash
# Phase 10 - Crawl4AI 過濾參數測試器快速啟動腳本

echo "🎯 Phase 10 - Crawl4AI 過濾參數測試器"
echo "=================================="

# 檢查 Python 版本
echo "📋 檢查環境..."
python3 --version

# 檢查必要檔案
echo "📁 檢查檔案結構..."
files=("models.py" "sqlite_reader.py" "filter_config.py" "crawl_test.py" ".env.example" "requirements.txt")
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✅ $file"
    else
        echo "  ❌ $file (缺少)"
    fi
done

echo ""
echo "🚀 快速啟動步驟："
echo "1. 安裝依賴："
echo "   pip install -r requirements.txt"
echo ""
echo "2. 設定環境變數："
echo "   cp .env.example .env"
echo "   # 編輯 .env 設定 DB_PATH"
echo ""
echo "3. 開始測試："
echo "   python3 crawl_test.py --sample 5"
echo ""
echo "4. 檢查結果："
echo "   ls results/raw/"
echo "   ls results/filtered/"
echo ""
echo "5. 對比效果："
echo "   diff results/raw/123_example.md results/filtered/123_example.md"
echo ""
echo "📚 更多資訊請參考："
echo "   - README.md - 基本使用指南"
echo "   - CLAUDE.md - 開發者文檔"
echo "   - CRAWL4AI_FILTERING_GUIDE.md - 完整過濾參數指南"