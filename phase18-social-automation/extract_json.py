#!/usr/bin/env python3
"""
JSON 抽取程式 - 從 Phase 18 生成的 Markdown 檔案中抽取結構化 JSON 內容

使用方式:
    python extract_json.py

功能:
    - 讀取 data/output/ 下的所有 .md 檔案
    - 抽取 JSON 內容並轉換為統一格式
    - 輸出到 data/json/ 對應目錄
"""

import os
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional


def find_json_blocks(content: str) -> List[str]:
    """找出 markdown 內容中的 JSON 區塊"""
    # 找到 Content (JSON Arrays) 或 Content (JSON Array) 之後的內容
    pattern = r'───────────────────\nContent \(JSON Array[s]?\)\n───────────────────\n(.*?)(?=\n---|\Z)'
    match = re.search(pattern, content, re.DOTALL)

    if not match:
        return []

    json_section = match.group(1).strip()

    # 提取 JSON 陣列 - 找到完整的 JSON 陣列結構
    json_arrays = []
    lines = json_section.split('\n')
    current_json = []
    bracket_count = 0
    in_json = False

    for line in lines:
        stripped = line.strip()

        # 開始新的 JSON 陣列
        if stripped.startswith('[') and not in_json:
            in_json = True
            current_json = [line]
            bracket_count = line.count('[') - line.count(']')
        elif in_json:
            current_json.append(line)
            bracket_count += line.count('[') - line.count(']')

            # JSON 陣列結束
            if bracket_count == 0:
                json_str = '\n'.join(current_json)
                json_arrays.append(json_str)
                current_json = []
                in_json = False

    return json_arrays


def parse_json_array(json_str: str) -> Optional[List[Dict]]:
    """解析 JSON 字符串為 Python 物件"""
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        return None


def convert_to_unified_format(data: List[Dict], platform: str) -> List[Dict]:
    """轉換為統一的多段落格式"""
    result = []

    for item in data:
        content = ""

        if platform.lower() == 'twitter':
            # Twitter 格式：使用 text 欄位
            content = item.get('text', '')
        elif platform.lower() in ['linkedin', 'ig']:
            # LinkedIn/IG 格式：合併 title 和 paragraph，並添加 Markdown 標題格式
            title = item.get('title_text', '')
            paragraph = item.get('paragraph', '')
            title_level = item.get('title_level', '')

            # 將 HTML 標題級別轉換為 Markdown 格式
            markdown_prefix = ""
            if title and title_level:
                if title_level == "H1":
                    markdown_prefix = "# "
                elif title_level == "H2":
                    markdown_prefix = "## "
                elif title_level == "H3":
                    markdown_prefix = "### "
                elif title_level == "H4":
                    markdown_prefix = "#### "
                elif title_level == "H5":
                    markdown_prefix = "##### "
                elif title_level == "H6":
                    markdown_prefix = "###### "

            if title and paragraph:
                content = f"{markdown_prefix}{title}\n\n{paragraph}"
            elif paragraph:
                content = paragraph
            elif title:
                content = f"{markdown_prefix}{title}" if markdown_prefix else title
        else:
            # 未知格式，嘗試找 content 相關欄位
            content = item.get('content', item.get('text', item.get('paragraph', '')))

        # 只添加有內容的項目
        if content.strip():
            result.append({
                "content": content.strip(),
                "image": "",
                "time": ""
            })

    return result


def extract_file(file_path: Path) -> Optional[List[Dict]]:
    """抽取單一檔案的 JSON 內容"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ 讀取檔案失敗 {file_path.name}: {e}")
        return None

    # 從檔名判斷平台 (18379_Twitter.md -> Twitter)
    platform = file_path.stem.split('_')[-1]

    # 找出 JSON 區塊
    json_blocks = find_json_blocks(content)
    if not json_blocks:
        print(f"⚠️  未找到 JSON 內容: {file_path.name}")
        return None

    # 解析並合併所有 JSON 區塊
    all_items = []
    for i, json_str in enumerate(json_blocks):
        parsed = parse_json_array(json_str)
        if parsed:
            all_items.extend(parsed)
        else:
            print(f"⚠️  JSON 解析失敗 (區塊 {i+1}): {file_path.name}")

    if not all_items:
        print(f"❌ 沒有有效的 JSON 內容: {file_path.name}")
        return None

    # 轉換為統一格式
    return convert_to_unified_format(all_items, platform)


def ensure_output_dir(output_path: Path) -> None:
    """確保輸出目錄存在"""
    output_path.mkdir(parents=True, exist_ok=True)


def save_json_file(data: List[Dict], output_path: Path) -> bool:
    """保存 JSON 檔案"""
    try:
        ensure_output_dir(output_path.parent)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"❌ 寫入檔案失敗 {output_path.name}: {e}")
        return False


def main():
    """主程式"""
    print("🚀 開始 JSON 抽取程序...\n")

    # 設定路徑
    input_base = Path("data/output")
    output_base = Path("data/json")

    if not input_base.exists():
        print(f"❌ 輸入目錄不存在: {input_base}")
        return

    # 統計變數
    total_files = 0
    success_count = 0
    error_files = []

    # 處理所有 provider 目錄 (gemini, chatgpt)
    for provider_dir in input_base.iterdir():
        if not provider_dir.is_dir():
            continue

        print(f"📁 處理 {provider_dir.name} 目錄...")

        # 處理該 provider 下的所有 markdown 檔案
        md_files = list(provider_dir.glob("*.md"))
        if not md_files:
            print(f"   ℹ️  沒有找到 .md 檔案")
            continue

        for md_file in md_files:
            total_files += 1
            print(f"   📄 {md_file.name}", end="")

            # 抽取 JSON 內容
            json_data = extract_file(md_file)
            if json_data is None:
                error_files.append(md_file.name)
                print()  # 換行
                continue

            # 構建輸出路徑
            output_dir = output_base / provider_dir.name
            output_file = output_dir / f"{md_file.stem}.json"

            # 保存檔案
            if save_json_file(json_data, output_file):
                success_count += 1
                print(f" → ✅ 已保存 ({len(json_data)} 項目)")
            else:
                error_files.append(md_file.name)
                print()  # 換行

        print()  # provider 目錄間的空行

    # 顯示統計結果
    print("=" * 50)
    print(f"📊 處理統計:")
    print(f"   總檔案數: {total_files}")
    print(f"   成功處理: {success_count}")
    print(f"   失敗處理: {len(error_files)}")

    if error_files:
        print(f"\n❌ 失敗檔案:")
        for file_name in error_files:
            print(f"   • {file_name}")
    else:
        print(f"\n🎉 所有檔案處理成功！")


if __name__ == "__main__":
    main()