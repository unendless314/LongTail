#!/usr/bin/env python3
"""
自動為 JSON 檔案的第一則推文添加時間戳記

使用方式：
  python3 scripts/add-timestamps.py [options]

選項：
  --start-time TIME    指定開始時間（選填，預設為下一個整點）
  --interval N         檔案間隔分鐘數（預設：60）
  --dir PATH           JSON 檔案目錄（預設：posts/json）
  --dry-run            模擬執行，不實際修改檔案
  --help, -h           顯示此說明
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path


def get_next_full_hour():
    """計算下一個整點時間"""
    now = datetime.now()
    next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return next_hour


def parse_custom_time(time_str):
    """
    解析自訂時間字串

    支援格式：
    - "YYYY-MM-DD HH:MM:SS"
    - "YYYY-MM-DD HH:MM"
    - "HH:MM" (使用今天或明天)
    """
    if not time_str:
        return None

    time_str = time_str.strip()

    # 完整格式：YYYY-MM-DD HH:MM:SS
    try:
        return datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        pass

    # 格式：YYYY-MM-DD HH:MM
    try:
        return datetime.strptime(time_str, "%Y-%m-%d %H:%M")
    except ValueError:
        pass

    # 簡短格式：HH:MM
    try:
        time_parts = time_str.split(':')
        if len(time_parts) == 2:
            hours, minutes = int(time_parts[0]), int(time_parts[1])
            now = datetime.now()
            target = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)

            # 如果指定時間已過，使用明天
            if target <= now:
                target += timedelta(days=1)

            return target
    except ValueError:
        pass

    return None


def calculate_timestamp(start_date, file_index, interval_minutes):
    """計算時間戳記"""
    target = start_date + timedelta(minutes=file_index * interval_minutes)
    return target.strftime("%Y-%m-%d %H:%M:%S")


def format_display_time(dt):
    """格式化顯示時間"""
    now = datetime.now()
    date_str = dt.strftime("%Y-%m-%d")
    time_str = dt.strftime("%H:%M")

    if dt.date() == now.date():
        date_label = f"{date_str} (今天)"
    elif dt.date() == (now + timedelta(days=1)).date():
        date_label = f"{date_str} (明天)"
    else:
        date_label = date_str

    return f"{date_label} {time_str}"


def process_json_file(file_path, timestamp, dry_run):
    """
    處理單一 JSON 檔案

    Returns:
        bool: True=成功處理, False=跳過, None=錯誤
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        if not isinstance(data, list) or len(data) == 0:
            print(f"⚠️  {os.path.basename(file_path)} - 檔案格式錯誤或為空")
            return None

        # 檢查第一則是否已有時間
        if data[0].get('time') and data[0]['time'].strip():
            print(f"⏭️  {os.path.basename(file_path)} - 已有時間 ({data[0]['time']})，跳過")
            return False

        # 更新第一則的時間
        data[0]['time'] = timestamp

        if dry_run:
            print(f"🔍 [模擬] {os.path.basename(file_path)} - 將設定為 {timestamp}")
            return True

        # 寫回檔案（保持格式美觀）
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"✅ {os.path.basename(file_path)} - 已設定為 {timestamp}")
        return True

    except json.JSONDecodeError as e:
        print(f"❌ {os.path.basename(file_path)} - JSON 格式錯誤: {e}")
        return None
    except Exception as e:
        print(f"❌ {os.path.basename(file_path)} - 處理失敗: {e}")
        return None


def main():
    """主程式"""
    parser = argparse.ArgumentParser(
        description='自動為 JSON 檔案的第一則推文添加時間戳記',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例：
  # 使用預設值（自動計算下一個整點開始，每小時一個檔案）
  python3 scripts/add-timestamps.py

  # 指定明天早上9點開始
  python3 scripts/add-timestamps.py --start-time "2025-10-03 09:00"

  # 使用下一個整點，但間隔改為30分鐘
  python3 scripts/add-timestamps.py --interval 30

  # 模擬執行，不實際修改檔案
  python3 scripts/add-timestamps.py --dry-run
        """
    )

    parser.add_argument(
        '--start-time',
        type=str,
        help='指定開始時間（選填，預設為下一個整點）'
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=60,
        help='檔案間隔分鐘數（預設：60）'
    )
    parser.add_argument(
        '--dir',
        type=str,
        default='posts/json',
        help='JSON 檔案目錄（預設：posts/json）'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='模擬執行，不實際修改檔案'
    )

    args = parser.parse_args()

    # 決定開始時間
    if args.start_time:
        start_date = parse_custom_time(args.start_time)
        if not start_date:
            print(f"❌ 無效的時間格式: {args.start_time}")
            print('   支援格式: "YYYY-MM-DD HH:MM:SS" 或 "YYYY-MM-DD HH:MM" 或 "HH:MM"')
            sys.exit(1)
    else:
        start_date = get_next_full_hour()

    now = datetime.now()
    minutes_until_start = int((start_date - now).total_seconds() / 60)

    print('\n📅 批次添加時間戳記工具\n')
    print(f"執行時間: {format_display_time(now)}")
    print(f"開始發布: {format_display_time(start_date)}", end='')
    if minutes_until_start > 0:
        print(f" ({minutes_until_start} 分鐘後)")
    else:
        print()
    print(f"檔案間隔: {args.interval} 分鐘")
    print(f"目錄: {args.dir}")
    print(f"模式: {'🔍 模擬執行' if args.dry_run else '✏️  實際執行'}\n")

    # 檢查目錄是否存在
    json_dir = Path(args.dir)
    if not json_dir.exists():
        print(f"❌ 目錄不存在: {args.dir}")
        sys.exit(1)

    # 讀取所有 JSON 檔案並排序
    files = sorted([f for f in json_dir.glob('*.json')])

    if not files:
        print('📭 目錄中沒有找到 JSON 檔案')
        sys.exit(0)

    print(f"找到 {len(files)} 個 JSON 檔案\n")

    # 處理每個檔案
    processed_count = 0
    skipped_count = 0
    error_count = 0

    for index, file_path in enumerate(files):
        timestamp = calculate_timestamp(start_date, index, args.interval)
        result = process_json_file(file_path, timestamp, args.dry_run)

        if result is True:
            processed_count += 1
        elif result is False:
            skipped_count += 1
        else:
            error_count += 1

    # 顯示摘要
    print('\n📊 執行摘要：')
    print(f"  ✅ 成功處理: {processed_count}")
    print(f"  ⏭️  跳過: {skipped_count}")
    print(f"  ❌ 錯誤: {error_count}")

    if args.dry_run:
        print('\n💡 這是模擬執行，沒有實際修改檔案。移除 --dry-run 以實際執行。')
    elif processed_count > 0:
        print(f'\n✨ 完成！第一個檔案將在 {minutes_until_start} 分鐘後發布。')


if __name__ == '__main__':
    main()
