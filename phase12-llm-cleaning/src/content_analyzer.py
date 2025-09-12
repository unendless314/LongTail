import re
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class ContentStats:
    file_size: int
    line_count: int
    paragraph_count: int
    heading_count: int
    link_count: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'file_size': self.file_size,
            'line_count': self.line_count,
            'paragraph_count': self.paragraph_count,
            'heading_count': self.heading_count,
            'link_count': self.link_count
        }


@dataclass
class ComparisonReport:
    before: ContentStats
    after: ContentStats
    size_change: int
    line_change: int
    paragraph_change: int
    heading_change: int
    link_change: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'before_stats': self.before.to_dict(),
            'after_stats': self.after.to_dict(),
            'changes': {
                'size_change': self.size_change,
                'line_change': self.line_change,
                'paragraph_change': self.paragraph_change,
                'heading_change': self.heading_change,
                'link_change': self.link_change
            }
        }


def analyze_content(content: str) -> ContentStats:
    """Analyze markdown content and return statistics"""
    
    # File size in bytes (UTF-8 encoded)
    file_size = len(content.encode('utf-8'))
    
    # Line count
    line_count = len(content.splitlines())
    
    # Paragraph count - non-empty paragraphs separated by double newlines
    paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
    paragraph_count = len(paragraphs)
    
    # Heading count - markdown headers (# ## ### etc.)
    heading_pattern = r'^#{1,6}\s+'
    heading_count = len(re.findall(heading_pattern, content, re.MULTILINE))
    
    # Link count - markdown links [text](url) and image links ![alt](url)
    link_pattern = r'!?\[.*?\]\([^)]+\)'
    link_count = len(re.findall(link_pattern, content))
    
    return ContentStats(
        file_size=file_size,
        line_count=line_count,
        paragraph_count=paragraph_count,
        heading_count=heading_count,
        link_count=link_count
    )


def compare_stats(before: ContentStats, after: ContentStats) -> ComparisonReport:
    """Compare before and after statistics"""
    
    return ComparisonReport(
        before=before,
        after=after,
        size_change=after.file_size - before.file_size,
        line_change=after.line_count - before.line_count,
        paragraph_change=after.paragraph_count - before.paragraph_count,
        heading_change=after.heading_count - before.heading_count,
        link_change=after.link_count - before.link_count
    )


def format_stats_summary(stats: ContentStats) -> str:
    """Format statistics for logging"""
    return (f"Size: {stats.file_size} bytes, "
            f"Lines: {stats.line_count}, "
            f"Paragraphs: {stats.paragraph_count}, "
            f"Headings: {stats.heading_count}, "
            f"Links: {stats.link_count}")


def format_comparison_summary(comparison: ComparisonReport) -> str:
    """Format comparison report for logging"""
    changes = []
    if comparison.size_change != 0:
        changes.append(f"Size: {comparison.size_change:+d}")
    if comparison.line_change != 0:
        changes.append(f"Lines: {comparison.line_change:+d}")
    if comparison.paragraph_change != 0:
        changes.append(f"Paragraphs: {comparison.paragraph_change:+d}")
    if comparison.heading_change != 0:
        changes.append(f"Headings: {comparison.heading_change:+d}")
    if comparison.link_change != 0:
        changes.append(f"Links: {comparison.link_change:+d}")
    
    return "Changes: " + (", ".join(changes) if changes else "None")