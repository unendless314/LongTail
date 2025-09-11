#!/bin/bash

# Phase 10 批量 ID 爬取腳本
# 用法: 直接雙擊執行，會自動讀取同目錄下的 ids.txt

# 切換到腳本所在目錄
cd "$(dirname "$0")"

# 檢查 ids.txt 是否存在
if [ ! -f "ids.txt" ]; then
    echo "❌ 錯誤: ids.txt 文件不存在"
    echo "   請在同目錄下建立 ids.txt，每行一個 ID"
    read -p "按 Enter 鍵退出..."
    exit 1
fi

echo "📁 從 ids.txt 讀取 ID"
IDS=$(cat ids.txt | tr '\n' ',' | tr -d ' ')

# 分割 ID 並執行
IFS=',' read -ra ID_ARRAY <<< "$IDS"

echo "🚀 開始批量處理 ${#ID_ARRAY[@]} 個 ID"
echo "================================"

SUCCESS=0
FAILED=0

for ID in "${ID_ARRAY[@]}"; do
    # 跳過空值
    if [ -z "$ID" ]; then
        continue
    fi
    
    echo -e "\n[$(($SUCCESS + $FAILED + 1))] 處理 ID: $ID"
    
    if python3 crawl_test.py --id "$ID"; then
        echo "✅ ID $ID 處理成功"
        ((SUCCESS++))
    else
        echo "❌ ID $ID 處理失敗"
        ((FAILED++))
    fi
done

echo -e "\n================================"
echo "✨ 批量處理完成！"
echo "📊 成功: $SUCCESS, 失敗: $FAILED"
echo "📁 結果查看: ls -la results/"
echo -e "\n按 Enter 鍵退出..."
read