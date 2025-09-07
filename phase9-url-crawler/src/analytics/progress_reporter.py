"""ProgressReporter - 進度展示"""


class ProgressReporter:
    """進度展示報告器"""
    
    def __init__(self):
        """初始化進度報告器"""
        pass
    
    def print_progress(self, current: int, total: int) -> None:
        """打印當前進度"""
        raise NotImplementedError("ProgressReporter.print_progress() - To be implemented")
    
    def print_final_report(self) -> None:
        """打印最終報告"""
        raise NotImplementedError("ProgressReporter.print_final_report() - To be implemented")