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
from typing import List, Dict, Tuple, Optional
from utils import clean_directory, move_files

# 定義專案根目錄（phase22 的上層目錄）
ROOT_DIR = Path(__file__).parent.parent.absolute()

# 定義各 Phase 路徑
PHASES = {
    16: ROOT_DIR / "phase16-url-collection",
    17: ROOT_DIR / "phase17-llm-screening",
    15: ROOT_DIR / "phase15-chatgpt-scraping",
    13: ROOT_DIR / "phase13-news-overview",
    18: ROOT_DIR / "phase18-social-automation"
}

# 檔案搬移設定
PHASE15_OUTPUT = ROOT_DIR / "phase15-chatgpt-scraping/data/output/markdown"
PHASE13_INPUT = ROOT_DIR / "phase13-news-overview/data/input"
PHASE13_OUTPUT = ROOT_DIR / "phase13-news-overview/data/output"
PHASE18_INPUT = ROOT_DIR / "phase18-social-automation/data/input"

# Phase 18 清理路徑
PHASE18_OUTPUT_GEMINI = ROOT_DIR / "phase18-social-automation/data/output/gemini"
PHASE18_OUTPUT_CHATGPT = ROOT_DIR / "phase18-social-automation/data/output/chatgpt"
PHASE18_JSON_GEMINI = ROOT_DIR / "phase18-social-automation/data/json/gemini"
PHASE18_JSON_CHATGPT = ROOT_DIR / "phase18-social-automation/data/json/chatgpt"

# Phase 21 路徑
PHASE21_DIR = ROOT_DIR / "phase21-threads-scheduler"
PHASE21_POSTS_JSON = ROOT_DIR / "phase21-threads-scheduler/posts/json"


def print_step(step_num, total, message):
    """顯示執行步驟"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"\n{'='*60}")
    print(f"[{timestamp}] Step {step_num}/{total}: {message}")
    print(f"{'='*60}")


def run_phase_script(
    phase_dir: Path,
    script_name: str = "main.py",
    description: Optional[str] = None,
    pre_clean: Optional[List[Tuple[Path, List[str]]]] = None
):
    """通用的 Phase 腳本執行函數

    Args:
        phase_dir: Phase 目錄路徑
        script_name: 要執行的腳本檔名（預設 main.py）
        description: 成功訊息描述
        pre_clean: 執行前要清理的資料夾列表 [(path, patterns), ...]
    """
    # 前置清理
    if pre_clean:
        for clean_path, patterns in pre_clean:
            clean_directory(clean_path, patterns=patterns)

    # 執行腳本
    script_path = phase_dir / script_name
    if not script_path.exists():
        raise FileNotFoundError(f"找不到 {script_path}")

    print(f"\n執行: python3 {script_path}")
    result = subprocess.run(
        ["python3", script_name],
        cwd=phase_dir,
        capture_output=False
    )

    if result.returncode != 0:
        raise RuntimeError(f"{description or script_name} 執行失敗 (exit code: {result.returncode})")

    print(f"✅ {description or script_name} 執行完成")


def run_phase(phase_num):
    """執行指定 Phase 的 main.py"""
    phase_dir = PHASES[phase_num]
    run_phase_script(
        phase_dir=phase_dir,
        script_name="main.py",
        description=f"Phase {phase_num}"
    )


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

    注意：不會自動清空目標資料夾，請在調用前使用 clean_directory()

    Returns:
        Tuple[int, int]: (成功搬移數, 失敗數)
    """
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


def main():
    """主流程"""
    print("\n" + "="*60)
    print("LongTail Pipeline 自動執行腳本")
    print("流程: Phase 16 → 17 → [清理] → 15 → [搬移] → 13 → [選擇] → 18 → 21")
    print("="*60)

    start_time = datetime.now()

    try:
        # Step 1: Phase 16 - URL收集
        print_step(1, 10, "執行 Phase 16 (URL收集)")
        run_phase(16)

        # Step 2: Phase 17 - LLM篩選
        print_step(2, 10, "執行 Phase 17 (LLM篩選)")
        run_phase(17)

        # Step 3: 清空 Phase 15 輸出資料夾
        print_step(3, 10, "清空 Phase 15 輸出資料夾")
        clean_directory(PHASE15_OUTPUT, patterns=["*.md"])

        # Step 4: Phase 15 - ChatGPT抓取
        print_step(4, 10, "執行 Phase 15 (ChatGPT抓取markdown)")
        run_phase(15)

        # Step 5: 檔案搬移
        print_step(5, 10, "搬移 markdown 檔案到 Phase 13")
        clean_directory(PHASE13_INPUT, patterns=["*.md"])
        success, fail = move_files(
            source_dir=PHASE15_OUTPUT,
            target_dir=PHASE13_INPUT,
            pattern="*.md"
        )
        if success == 0:
            print("⚠️  警告: Phase 15 沒有產出任何 markdown 檔案")

        # Step 6: Phase 13 - 新聞總覽
        print_step(6, 10, "執行 Phase 13 (新聞總覽摘要)")
        run_phase(13)

        # 完成第一階段
        elapsed = datetime.now() - start_time
        print("\n" + "="*60)
        print(f"🎉 內容收集階段完成！耗時: {elapsed}")
        print("="*60)

        # Step 7: 互動式文章選擇
        print("\n接下來進行文章審核與選擇...")
        input("按 Enter 繼續，或 Ctrl+C 中斷...")

        print_step(7, 10, "互動式文章選擇")

        # 載入最新的 overview JSON
        json_path = get_latest_overview_json()
        print(f"載入文章清單: {json_path.name}")
        articles = load_articles_from_json(json_path)

        if not articles:
            raise RuntimeError("沒有找到任何文章")

        # 顯示文章列表
        display_articles(articles)

        # 取得使用者選擇
        selections = get_user_selection(len(articles))

        # 清空 Phase 18 input
        clean_directory(PHASE18_INPUT, patterns=["*.md"])

        # 搬移選中的文章
        if selections:
            success, fail = move_selected_articles(articles, selections)
        else:
            print("\n未選擇任何文章，Phase 18 input 已清空")

        # Step 8: Phase 18 - 社交平台內容生成
        print_step(8, 10, "執行 Phase 18 (社交平台內容生成)")
        clean_directory(PHASE18_OUTPUT_GEMINI, patterns=["*.md"])
        clean_directory(PHASE18_OUTPUT_CHATGPT, patterns=["*.md"])
        run_phase(18)

        # Step 9: JSON 抽取工具
        print_step(9, 10, "執行 JSON 抽取工具")
        clean_directory(PHASE18_JSON_GEMINI, patterns=["*.json"])
        clean_directory(PHASE18_JSON_CHATGPT, patterns=["*.json"])
        run_phase_script(
            phase_dir=PHASES[18],
            script_name="extract_json.py",
            description="JSON 抽取"
        )

        # Step 10: 互動式 Threads 發布
        print_step(10, 10, "互動式 Threads 發布流程")

        # 清空 Phase 21 posts/json
        clean_directory(PHASE21_POSTS_JSON, patterns=["*.json"])

        # 搬移 gemini/*_LinkedIn.json 到 Phase 21
        success, fail = move_files(
            source_dir=PHASE18_JSON_GEMINI,
            target_dir=PHASE21_POSTS_JSON,
            pattern="*_LinkedIn.json"
        )

        if success == 0:
            raise FileNotFoundError("找不到任何 LinkedIn JSON 檔案，無法繼續發布流程")

        # 第一次確認 - 審核內容
        print("\n" + "="*60)
        print("JSON 檔案已準備好，請審核內容")
        print(f"審核路徑: {PHASE21_POSTS_JSON}")
        print("="*60)

        confirm1 = input("\n確認審核完畢並準備添加時間戳記? (y/n): ").strip().lower()

        if confirm1 != 'y':
            print("\n⚠️  使用者取消，退出發布流程")
            return 0

        # 自動添加時間戳記
        print("\n執行: node scripts/add-timestamps.js")
        result = subprocess.run(
            ["node", "scripts/add-timestamps.js"],
            cwd=PHASE21_DIR,
            capture_output=False
        )

        if result.returncode != 0:
            raise RuntimeError(f"add-timestamps.js 執行失敗 (exit code: {result.returncode})")

        print("✅ 時間戳記設定完成")

        # 第二次確認 - 確認發布
        print("\n" + "="*60)
        print("時間戳記已設定完成")
        print("="*60)

        confirm2 = input("\n確認立即執行 Threads 發布? (y/n): ").strip().lower()

        if confirm2 != 'y':
            print("\n⚠️  使用者取消自動發布")
            print("JSON 檔案已準備好，您可稍後手動執行: cd phase21-threads-scheduler && npm start")
            return 0

        # 自動執行發布
        print("\n執行: npm start")
        result = subprocess.run(
            ["npm", "start"],
            cwd=PHASE21_DIR,
            capture_output=False
        )

        if result.returncode != 0:
            raise RuntimeError(f"npm start 執行失敗 (exit code: {result.returncode})")

        # 全部完成
        total_elapsed = datetime.now() - start_time
        print("\n" + "="*60)
        print(f"🎉 完整 Pipeline 執行完成！總耗時: {total_elapsed}")
        print("="*60)
        print("\n已完成從 URL 收集到 Threads 發布的完整流程")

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
