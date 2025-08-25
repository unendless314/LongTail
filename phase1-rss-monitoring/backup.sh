#!/bin/bash
# 簡單的版本備份腳本

backup_file() {
    if [ -z "$1" ]; then
        echo "用法: ./backup.sh <filename>"
        echo "例如: ./backup.sh main.py"
        exit 1
    fi
    
    file=$1
    basename=$(basename "$file" .py)
    
    # 找到下一個版本號  
    last_version=$(ls .temp/${basename}_v*.py 2>/dev/null | grep -o 'v[0-9]\+' | sed 's/v//' | sort -n | tail -1)
    
    if [ -z "$last_version" ]; then
        next_version=1
    else
        next_version=$((last_version + 1))
    fi
    
    backup_name=".temp/${basename}_v${next_version}.py"
    
    cp "$file" "$backup_name"
    echo "✅ 備份完成: $file → $backup_name"
    
    # 顯示所有版本
    echo "📋 現有版本:"
    ls -la .temp/${basename}_v*.py 2>/dev/null | awk '{print "   " $9 " (" $5 " bytes, " $6 " " $7 ")"}'
}

restore_file() {
    if [ -z "$1" ] || [ -z "$2" ]; then
        echo "用法: ./backup.sh restore <filename> <version>"
        echo "例如: ./backup.sh restore main.py 2"
        exit 1
    fi
    
    file=$1
    version=$2
    basename=$(basename "$file" .py)
    source_file=".temp/${basename}_v${version}.py"
    
    if [ ! -f "$source_file" ]; then
        echo "❌ 版本不存在: $source_file"
        echo "📋 可用版本:"
        ls .temp/${basename}_v*.py 2>/dev/null
        exit 1
    fi
    
    cp "$source_file" "$file"
    echo "✅ 恢復完成: $source_file → $file"
}

# 主邏輯
case "$1" in
    "restore")
        restore_file "$2" "$3"
        ;;
    *)
        backup_file "$1"
        ;;
esac