#!/usr/bin/env python3
"""
Pipeline Orchestrator 工具函數
提供跨 Phase 通用的輔助功能
"""

import shutil
from pathlib import Path
from typing import Union, List, Tuple


def clean_directory(
    directory: Union[str, Path],
    patterns: List[str] = None,
    create_if_missing: bool = True,
    verbose: bool = True
) -> int:
    """
    清空指定目錄中的檔案

    Args:
        directory: 要清空的目錄路徑
        patterns: 檔案匹配模式列表（預設: ["*.md"]）
        create_if_missing: 如果目錄不存在，是否建立（預設: True）
        verbose: 是否輸出詳細訊息（預設: True）

    Returns:
        int: 刪除的檔案數量

    Examples:
        # 清空所有 markdown 檔案
        clean_directory("data/output")

        # 清空多種檔案類型
        clean_directory("data/temp", patterns=["*.md", "*.json", "*.csv"])

        # 靜默模式
        clean_directory("data/cache", verbose=False)
    """
    directory = Path(directory)
    patterns = patterns or ["*.md"]
    deleted_count = 0

    if verbose:
        print(f"\n清空資料夾: {directory}")

    # 目錄不存在的處理
    if not directory.exists():
        if create_if_missing:
            directory.mkdir(parents=True, exist_ok=True)
            if verbose:
                print(f"  建立資料夾: {directory}")
        else:
            if verbose:
                print(f"  ⚠️  資料夾不存在: {directory}")
        return 0

    # 按照模式刪除檔案
    for pattern in patterns:
        for file in directory.glob(pattern):
            if file.is_file():
                file.unlink()
                if verbose:
                    print(f"  刪除: {file.name}")
                deleted_count += 1

    if verbose:
        if deleted_count > 0:
            print(f"✅ 已刪除 {deleted_count} 個檔案")
        else:
            print("  （資料夾已是空的）")

    return deleted_count


def clean_multiple_directories(directories: dict, verbose: bool = True) -> dict:
    """
    批量清空多個目錄

    Args:
        directories: {目錄路徑: 檔案模式列表} 的字典
        verbose: 是否輸出詳細訊息

    Returns:
        dict: {目錄路徑: 刪除數量} 的字典

    Example:
        results = clean_multiple_directories({
            "data/phase15/output": ["*.md"],
            "data/phase13/input": ["*.md"],
            "data/temp": ["*.md", "*.json"]
        })
    """
    results = {}

    if verbose:
        print("\n" + "="*60)
        print("批量清空資料夾")
        print("="*60)

    for directory, patterns in directories.items():
        count = clean_directory(directory, patterns, verbose=verbose)
        results[str(directory)] = count

    if verbose:
        print("\n" + "="*60)
        total = sum(results.values())
        print(f"✅ 批量清空完成，共刪除 {total} 個檔案")
        print("="*60)

    return results


def move_files(
    source_dir: Union[str, Path],
    target_dir: Union[str, Path],
    pattern: str = "*.md",
    verbose: bool = True
) -> Tuple[int, int]:
    """
    搬移檔案到目標資料夾

    注意：此函數不會自動清空目標資料夾，請在調用前使用 clean_directory() 清空

    Args:
        source_dir: 來源資料夾
        target_dir: 目標資料夾
        pattern: 檔案匹配模式（預設 *.md）
        verbose: 是否顯示詳細訊息（預設 True）

    Returns:
        Tuple[int, int]: (成功數, 失敗數)

    Examples:
        # 先清空，再搬移
        clean_directory("phase13/input", patterns=["*.md"])
        move_files("phase15/output", "phase13/input")

        # 搬移特定格式的 JSON 檔案
        clean_directory("phase21/posts", patterns=["*.json"])
        move_files("phase18/json", "phase21/posts", pattern="*_LinkedIn.json")
    """
    source_dir = Path(source_dir)
    target_dir = Path(target_dir)

    # 確保目標資料夾存在
    target_dir.mkdir(parents=True, exist_ok=True)

    # 搜尋來源檔案
    if verbose:
        print(f"\n複製檔案: {source_dir} → {target_dir}")

    if not source_dir.exists():
        if verbose:
            print(f"⚠️  來源資料夾不存在: {source_dir}")
        return 0, 0

    files = list(source_dir.glob(pattern))

    if not files:
        if verbose:
            print("⚠️  找不到任何符合的檔案")
        return 0, 0

    # 複製檔案
    success_count = 0
    fail_count = 0

    for src_file in files:
        dst_file = target_dir / src_file.name
        try:
            shutil.copy2(src_file, dst_file)
            if verbose:
                print(f"  ✓ {src_file.name}")
            success_count += 1
        except Exception as e:
            if verbose:
                print(f"  ✗ {src_file.name} - 錯誤: {e}")
            fail_count += 1

    if verbose:
        print(f"\n✅ 成功搬移 {success_count} 個檔案")

    return success_count, fail_count
