#!/bin/bash

# Phase 11 批量 ID 爬取腳本 (Universal Profile 專用)
# 用法: 直接雙擊執行，會自動讀取同目錄下的 ids.txt
# 功能: 僅使用 universal.yaml 套版進行內容抓取

# 切換到腳本所在目錄
cd "$(dirname "$0")"

echo "🔧 Phase 11 Universal Profile 批量爬取工具"
echo "📋 專用套版: universal.yaml (智能過濾版)"
echo "================================"

# 檢查 ids.txt 是否存在
if [ ! -f "ids.txt" ]; then
    echo "❌ 錯誤: ids.txt 文件不存在"
    echo "   請在同目錄下建立 ids.txt，每行一個 ID"
    read -p "按 Enter 鍵退出..."
    exit 1
fi

# 檢查 universal.yaml 是否存在
if [ ! -f "phase11-profiles/site-profiles/universal.yaml" ]; then
    echo "❌ 錯誤: universal.yaml 套版不存在"
    echo "   請確認 phase11-profiles/site-profiles/universal.yaml 文件存在"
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
echo "📋 使用套版: universal (智能過濾版)"
echo "================================"

# 使用 Phase 11 的 crawl_compare.py 批量處理所有 ID
echo "⏳ 執行 Universal 套版爬取..."
if python3 crawl_compare.py --ids "$IDS" --profiles universal; then
    echo -e "\n✅ Universal 套版批量處理完成！"
    
    # 統計結果
    UNIVERSAL_COUNT=$(ls -1 phase11-data/results/markdown/*_universal_*.md 2>/dev/null | wc -l)
    echo "📊 生成的 Universal 檔案數量: $UNIVERSAL_COUNT"
    echo "📁 結果目錄: phase11-data/results/markdown/"
    
    # 顯示最新生成的 universal 檔案
    echo -e "\n📄 Universal 套版生成的檔案:"
    ls -lt phase11-data/results/markdown/*_universal_*.md 2>/dev/null | head -5 | awk '{print "   • " $9}'
    
else
    echo -e "\n❌ Universal 套版批量處理失敗"
    echo "💡 建議檢查："
    echo "   1. DB_PATH 環境變數是否正確設定"
    echo "   2. Phase 8 資料庫是否可訪問"
    echo "   3. universal.yaml 套版配置是否正確"
    echo "   4. 網路連線是否正常"
fi

echo -e "\n================================"
echo "✨ Universal 套版批量爬取完成！"
echo "📋 生成檔案格式: {id}_universal_v1_{title}.md"
echo "💡 提示: 如需 Raw 版本，請使用 batch_crawl_raw.command"
echo -e "\n按 Enter 鍵退出..."
read