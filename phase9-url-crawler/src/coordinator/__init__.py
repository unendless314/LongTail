"""
Coordinator layer for Phase 9 URL Crawler

協調控制層，負責處理流程的狀態管理和調度策略：
- 處理狀態追蹤 (pending/processing/completed/failed)
- 斷點續傳機制
- 調度策略 (順序、優先級、批次等)
"""