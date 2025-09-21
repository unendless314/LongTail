#!/bin/bash

# Phase 11 批量 ID 爬取腳本 (Raw Profile 專用)
# 用法: 直接雙擊執行，會自動讀取同目錄下的 ids.txt
# 功能: 僅使用 raw 套版進行完整內容抓取

# 切換到腳本所在目錄
cd "$(dirname "$0")"

echo "🔧 Phase 11 Raw Profile 批量爬取工具"
echo "📋 專用套版: raw (完整內容版)"
echo "================================"

# 檢查 ids.txt 是否存在
if [ ! -f "ids.txt" ]; then
    echo "❌ 錯誤: ids.txt 文件不存在"
    echo "   請在同目錄下建立 ids.txt，每行一個 ID"
    read -p "按 Enter 鍵退出..."
    exit 1
fi

echo "📁 從 ids.txt 讀取 ID"
# 讀取所有 ID 並組合成逗號分隔的字符串
IDS=$(cat ids.txt | tr '\n' ',' | sed 's/,$//' | tr -d ' ')

# 移除末尾可能的空逗號
IDS=$(echo "$IDS" | sed 's/,*$//')

if [ -z "$IDS" ]; then
    echo "❌ 錯誤: ids.txt 為空或沒有有效的 ID"
    read -p "按 Enter 鍵退出..."
    exit 1
fi

echo "🚀 開始批量處理 ID: $IDS"
echo "📋 使用套版: raw (完整內容版，最小過濾)"
echo "================================"

# 使用 Phase 11 的 crawl_compare.py 批量處理所有 ID
echo "⏳ 執行 Raw 套版爬取..."
if python3 crawl_compare.py --ids "$IDS" --profiles raw; then
    echo -e "\n✅ Raw 套版批量處理完成！"
    
    # 統計結果
    RAW_COUNT=$(ls -1 phase11-data/results/markdown/*_raw_*.md 2>/dev/null | wc -l)
    echo "📊 生成的 Raw 檔案數量: $RAW_COUNT"
    echo "📁 結果目錄: phase11-data/results/markdown/"
    
    # 顯示最新生成的 raw 檔案
    echo -e "\n📄 Raw 套版生成的檔案:"
    ls -lt phase11-data/results/markdown/*_raw_*.md 2>/dev/null | head -5 | awk '{print "   • " $9}'
    
else
    echo -e "\n❌ Raw 套版批量處理失敗"
    echo "💡 建議檢查："
    echo "   1. DB_PATH 環境變數是否正確設定"
    echo "   2. Phase 8 資料庫是否可訪問"
    echo "   3. 網路連線是否正常"
fi

echo -e "\n================================"
echo "✨ Raw 套版批量爬取完成！"
echo "📋 生成檔案格式: {id}_raw_v1_{title}.md"
echo "💡 提示: 如需 Universal 版本，請使用 batch_crawl_universal.command"
echo -e "\n按 Enter 鍵退出..."
read