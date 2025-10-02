#!/usr/bin/env python3
"""
LongTail Pipeline Orchestrator
自動執行 Phase 16 → 17 → 15 → 13 的完整流程
包含互動式文章選擇與自動搬移功能
"""

import subprocess
import shutil
import os
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple

# 定義專案根目錄（phase22 的上層目錄）
ROOT_DIR = Path(__file__).parent.parent.absolute()

# 定義各 Phase 路徑
PHASES = {
    16: ROOT_DIR / "phase16-url-collection",
    17: ROOT_DIR / "phase17-llm-screening",
    15: ROOT_DIR / "phase15-chatgpt-scraping",
    13: ROOT_DIR / "phase13-news-overview"
}

# 檔案搬移設定
PHASE15_OUTPUT = ROOT_DIR / "phase15-chatgpt-scraping/data/output/markdown"
PHASE13_INPUT = ROOT_DIR / "phase13-news-overview/data/input"
PHASE13_OUTPUT = ROOT_DIR / "phase13-news-overview/data/output"
PHASE18_INPUT = ROOT_DIR / "phase18-social-automation/data/input"


def print_step(step_num, total, message):
    """顯示執行步驟"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"\n{'='*60}")
    print(f"[{timestamp}] Step {step_num}/{total}: {message}")
    print(f"{'='*60}")


def run_phase(phase_num):
    """執行指定 Phase 的 main.py"""
    phase_dir = PHASES[phase_num]
    main_py = phase_dir / "main.py"

    if not main_py.exists():
        raise FileNotFoundError(f"找不到 {main_py}")

    print(f"執行: python3 {main_py}")
    result = subprocess.run(
        ["python3", "main.py"],
        cwd=phase_dir,
        capture_output=False
    )

    if result.returncode != 0:
        raise RuntimeError(f"Phase {phase_num} 執行失敗 (exit code: {result.returncode})")

    print(f"✅ Phase {phase_num} 執行完成")


def move_markdown_files():
    """搬移 Phase 15 產出的 markdown 至 Phase 13 input"""
    print(f"\n清空目標資料夾: {PHASE13_INPUT}")

    # 清空 Phase 13 input 資料夾
    if PHASE13_INPUT.exists():
        for file in PHASE13_INPUT.glob("*.md"):
            file.unlink()
            print(f"  刪除: {file.name}")
    else:
        PHASE13_INPUT.mkdir(parents=True)
        print(f"  建立資料夾: {PHASE13_INPUT}")

    # 複製 Phase 15 的 markdown 檔案
    print(f"\n複製檔案: {PHASE15_OUTPUT} → {PHASE13_INPUT}")

    if not PHASE15_OUTPUT.exists():
        raise FileNotFoundError(f"找不到 Phase 15 輸出資料夾: {PHASE15_OUTPUT}")

    markdown_files = list(PHASE15_OUTPUT.glob("*.md"))

    if not markdown_files:
        print("⚠️  警告: Phase 15 沒有產出任何 markdown 檔案")
        return

    for src_file in markdown_files:
        dst_file = PHASE13_INPUT / src_file.name
        shutil.copy2(src_file, dst_file)
        print(f"  ✓ {src_file.name}")

    print(f"\n✅ 成功搬移 {len(markdown_files)} 個檔案")


def get_latest_overview_json() -> Path:
    """取得最新的 overview JSON 檔案"""
    json_files = list(PHASE13_OUTPUT.glob("*_overview.json"))

    if not json_files:
        raise FileNotFoundError(f"找不到 overview JSON 檔案於 {PHASE13_OUTPUT}")

    # 按檔名排序，取最新的
    latest_json = sorted(json_files)[-1]
    return latest_json


def load_articles_from_json(json_path: Path) -> List[Dict]:
    """從 JSON 檔案載入文章列表"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('articles', [])


def display_articles(articles: List[Dict]) -> None:
    """顯示文章列表供使用者選擇"""
    print("\n" + "="*60)
    print("請選擇要發布的文章（輸入編號，用空格分隔）：")
    print("="*60)

    for idx, article in enumerate(articles, 1):
        article_id = article.get('id', 'N/A')
        title = article.get('title', '無標題')
        print(f"{idx:2d}. [{article_id}] {title}")

    print("="*60)


def get_user_selection(max_num: int) -> List[int]:
    """取得使用者的選擇"""
    while True:
        try:
            user_input = input(f"\n輸入選擇 (例如: 1 3 5)，或輸入 'q' 取消: ").strip()

            if user_input.lower() == 'q':
                print("取消選擇")
                return []

            if not user_input:
                print("⚠️  未輸入任何選擇，請重新輸入")
                continue

            # 解析輸入
            selections = [int(x) for x in user_input.split()]

            # 驗證範圍
            if not all(1 <= x <= max_num for x in selections):
                print(f"⚠️  選擇超出範圍 (1-{max_num})，請重新輸入")
                continue

            # 去重並排序
            selections = sorted(set(selections))

            # 確認選擇
            print(f"\n已選擇 {len(selections)} 篇文章: {selections}")
            confirm = input("確認? (y/n): ").strip().lower()

            if confirm == 'y':
                return selections
            else:
                print("重新選擇...")
                continue

        except ValueError:
            print("⚠️  輸入格式錯誤，請輸入數字（用空格分隔）")
        except KeyboardInterrupt:
            print("\n\n取消選擇")
            return []


def move_selected_articles(articles: List[Dict], selections: List[int]) -> Tuple[int, int]:
    """
    根據使用者選擇搬移文章

    Returns:
        Tuple[int, int]: (成功搬移數, 失敗數)
    """
    if not selections:
        return 0, 0

    # 清空 Phase 18 input 資料夾
    print(f"\n清空目標資料夾: {PHASE18_INPUT}")
    if PHASE18_INPUT.exists():
        for file in PHASE18_INPUT.glob("*.md"):
            file.unlink()
            print(f"  刪除: {file.name}")
    else:
        PHASE18_INPUT.mkdir(parents=True)
        print(f"  建立資料夾: {PHASE18_INPUT}")

    # 搬移選中的文章
    print(f"\n搬移選中的文章到 Phase 18...")
    success_count = 0
    fail_count = 0

    for idx in selections:
        article = articles[idx - 1]  # 轉換為 0-based index
        article_id = article.get('id')

        # 在 Phase 13 input 中找到對應的 markdown 檔案
        matching_files = list(PHASE13_INPUT.glob(f"{article_id}_*.md"))

        if not matching_files:
            print(f"  ⚠️  找不到文章 ID {article_id} 的檔案")
            fail_count += 1
            continue

        src_file = matching_files[0]
        dst_file = PHASE18_INPUT / src_file.name

        try:
            shutil.copy2(src_file, dst_file)
            print(f"  ✓ {src_file.name}")
            success_count += 1
        except Exception as e:
            print(f"  ✗ {src_file.name} - 錯誤: {e}")
            fail_count += 1

    print(f"\n✅ 搬移完成: {success_count} 成功, {fail_count} 失敗")
    return success_count, fail_count


def cleanup_unselected_articles(articles: List[Dict], selections: List[int]) -> int:
    """清除未選中的文章"""
    if not selections:
        return 0

    selected_ids = {articles[idx - 1].get('id') for idx in selections}

    print(f"\n清除 Phase 13 input 中未選中的文章...")
    removed_count = 0

    for md_file in PHASE13_INPUT.glob("*.md"):
        # 從檔名提取 ID (格式: {id}_*.md)
        try:
            file_id = int(md_file.name.split('_')[0])

            if file_id not in selected_ids:
                md_file.unlink()
                print(f"  刪除: {md_file.name}")
                removed_count += 1
        except (ValueError, IndexError):
            # 無法解析 ID，跳過
            print(f"  ⚠️  無法解析檔名: {md_file.name}")
            continue

    print(f"✅ 已清除 {removed_count} 個未選中的文章")
    return removed_count


def interactive_article_selection():
    """互動式文章選擇流程"""
    print("\n" + "="*60)
    print("文章選擇與搬移工具")
    print("="*60)

    try:
        # 1. 載入最新的 overview JSON
        json_path = get_latest_overview_json()
        print(f"載入文章清單: {json_path.name}")

        articles = load_articles_from_json(json_path)

        if not articles:
            print("⚠️  沒有找到任何文章")
            return

        # 2. 顯示文章列表
        display_articles(articles)

        # 3. 取得使用者選擇
        selections = get_user_selection(len(articles))

        if not selections:
            print("\n未選擇任何文章，跳過搬移步驟")
            return

        # 4. 搬移選中的文章
        success, fail = move_selected_articles(articles, selections)

        # 5. 清除未選中的文章
        if success > 0:
            cleanup_unselected_articles(articles, selections)

        print("\n" + "="*60)
        print("✅ 文章選擇與搬移完成")
        print("="*60)

    except Exception as e:
        print(f"\n❌ 文章選擇過程發生錯誤: {e}")
        raise


def main():
    """主流程"""
    print("\n" + "="*60)
    print("LongTail Pipeline 自動執行腳本")
    print("流程: Phase 16 → 17 → 15 → [檔案搬移] → 13")
    print("="*60)

    start_time = datetime.now()

    try:
        # Step 1: Phase 16 - URL收集
        print_step(1, 6, "執行 Phase 16 (URL收集)")
        run_phase(16)

        # Step 2: Phase 17 - LLM篩選
        print_step(2, 6, "執行 Phase 17 (LLM篩選)")
        run_phase(17)

        # Step 3: Phase 15 - ChatGPT抓取
        print_step(3, 6, "執行 Phase 15 (ChatGPT抓取markdown)")
        run_phase(15)

        # Step 4: 檔案搬移
        print_step(4, 6, "清空 Phase 13 input 資料夾")
        print_step(5, 6, "搬移 markdown 檔案")
        move_markdown_files()

        # Step 6: Phase 13 - 新聞總覽
        print_step(6, 6, "執行 Phase 13 (新聞總覽摘要)")
        run_phase(13)

        # 完成第一階段
        elapsed = datetime.now() - start_time
        print("\n" + "="*60)
        print(f"🎉 自動化流程執行完成！耗時: {elapsed}")
        print("="*60)

        # 階段 2: 互動式文章選擇
        print("\n接下來進行文章審核與選擇...")
        input("按 Enter 繼續，或 Ctrl+C 中斷...")

        interactive_article_selection()

        # 全部完成
        total_elapsed = datetime.now() - start_time
        print("\n" + "="*60)
        print(f"🎉 完整 Pipeline 執行完成！總耗時: {total_elapsed}")
        print("="*60)
        print("\n選中的文章已準備好於 Phase 18 進行社交平台發布")

    except KeyboardInterrupt:
        print("\n\n⚠️  使用者中斷執行")
        return 1

    except Exception as e:
        print(f"\n❌ 錯誤: {e}")
        print("Pipeline 中斷")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
