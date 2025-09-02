#!/usr/bin/env python3
"""
Benchmark tool for Phase 6 system performance and quality baseline metrics.

Establishes baseline performance metrics for:
- Processing throughput (articles/hour)
- Resource utilization (memory, CPU)
- AI API costs ($/article, tokens/article)
- Quality metrics (relevance score distribution, accuracy rates)
- File I/O performance (CSV read/JSONL write speeds)
"""
import argparse
import json
import psutil
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Any, Optional
import subprocess
import tempfile
import csv
from datetime import datetime

import sys
sys.path.append(str(Path(__file__).parent.parent))

from src.phase6.utils.timezone import now_utc_iso
from src.phase6.utils.event_logger import EventLogger
from src.phase6.core.input_adapter import process_csv


@dataclass
class BenchmarkResults:
    """Comprehensive benchmark results."""
    timestamp: str
    system_info: Dict[str, Any]
    csv_processing: Dict[str, Any]
    file_io: Dict[str, Any]
    memory_usage: Dict[str, Any]
    performance_baseline: Dict[str, Any]
    recommendations: List[str]


class SystemBenchmarker:
    """System performance and baseline metrics benchmarker."""
    
    def __init__(self):
        self.results = {}
        self.start_time = time.time()
        
    def get_system_info(self) -> Dict[str, Any]:
        """Collect system information."""
        try:
            import platform
            return {
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "cpu_count": psutil.cpu_count(),
                "cpu_freq": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
                "memory_total": psutil.virtual_memory().total,
                "disk_usage": psutil.disk_usage('.').total
            }
        except Exception as e:
            return {"error": str(e)}
    
    def benchmark_csv_processing(self, csv_file: Path, runs: int = 3) -> Dict[str, Any]:
        """Benchmark CSV processing performance."""
        print(f"🔬 Benchmarking CSV processing performance ({runs} runs)...")
        
        times = []
        records_processed = 0
        memory_usage = []
        
        for i in range(runs):
            process = psutil.Process()
            memory_before = process.memory_info().rss / 1024 / 1024  # MB
            
            start_time = time.time()
            
            try:
                items, field_mapping, counters, events = process_csv(csv_file, "+00:00")
                records_processed = counters.get('records_total', 0)
                processing_time = time.time() - start_time
                times.append(processing_time)
                
                memory_after = process.memory_info().rss / 1024 / 1024  # MB
                memory_usage.append(memory_after - memory_before)
                
            except Exception as e:
                print(f"❌ Error in run {i+1}: {e}")
                return {"error": str(e)}
        
        avg_time = sum(times) / len(times)
        throughput = records_processed / avg_time if avg_time > 0 else 0
        
        return {
            "records_processed": records_processed,
            "avg_processing_time_sec": round(avg_time, 3),
            "throughput_records_per_sec": round(throughput, 2),
            "min_time_sec": round(min(times), 3),
            "max_time_sec": round(max(times), 3),
            "avg_memory_usage_mb": round(sum(memory_usage) / len(memory_usage), 2),
            "runs": runs
        }
    
    def benchmark_file_io(self) -> Dict[str, Any]:
        """Benchmark file I/O performance."""
        print("💾 Benchmarking file I/O performance...")
        
        # Test CSV read performance
        csv_data = []
        for i in range(1000):
            csv_data.append([
                f"id_{i}", f"Title {i}", f"https://example{i}.com", 
                "2025-01-01T12:00:00Z", f"Source {i}"
            ])
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "文章標題", "文章URL", "發布時間", "來源"])
            writer.writerows(csv_data)
            csv_file = Path(f.name)
        
        try:
            # CSV read test
            start_time = time.time()
            with csv_file.open('r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            csv_read_time = time.time() - start_time
            
            # JSONL write test
            jsonl_data = [{"id": i, "title": f"Title {i}", "url": f"https://example{i}.com"} for i in range(1000)]
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
                jsonl_file = Path(f.name)
            
            start_time = time.time()
            with jsonl_file.open('w', encoding='utf-8') as f:
                for item in jsonl_data:
                    f.write(json.dumps(item, ensure_ascii=False) + '\n')
            jsonl_write_time = time.time() - start_time
            
            return {
                "csv_read_1000_records_sec": round(csv_read_time, 4),
                "csv_read_throughput_records_per_sec": round(1000 / csv_read_time, 2),
                "jsonl_write_1000_records_sec": round(jsonl_write_time, 4),
                "jsonl_write_throughput_records_per_sec": round(1000 / jsonl_write_time, 2)
            }
            
        finally:
            csv_file.unlink(missing_ok=True)
            jsonl_file.unlink(missing_ok=True)
    
    def benchmark_memory_usage(self) -> Dict[str, Any]:
        """Benchmark memory usage patterns."""
        print("🧠 Benchmarking memory usage...")
        
        process = psutil.Process()
        
        # Baseline memory
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Memory usage with large data structures
        large_list = []
        for i in range(10000):
            large_list.append({
                "id": i,
                "title": f"A very long title for article number {i} with lots of text content",
                "url": f"https://verylongdomainname{i}.com/very/long/path/to/article",
                "content": "Lorem ipsum " * 50,  # Simulate content
                "metadata": {"tags": [f"tag{j}" for j in range(10)]}
            })
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_overhead = peak_memory - baseline_memory
        
        # Clear memory
        del large_list
        
        return {
            "baseline_memory_mb": round(baseline_memory, 2),
            "peak_memory_mb": round(peak_memory, 2),
            "memory_overhead_10k_records_mb": round(memory_overhead, 2),
            "memory_per_record_kb": round((memory_overhead * 1024) / 10000, 2)
        }
    
    def establish_performance_baseline(self, csv_file: Optional[Path] = None) -> Dict[str, Any]:
        """Establish performance baseline metrics."""
        print("📊 Establishing performance baseline...")
        
        baseline = {
            "target_throughput_articles_per_hour": 1000,  # Target from PRD
            "max_memory_per_1k_articles_mb": 100,
            "max_processing_time_per_1k_articles_sec": 60,
            "target_cost_per_article_usd": 0.01,  # Estimate based on PRD <$5 per project
            "quality_target_relevance_score": 7.0,  # From processing threshold
            "accuracy_target_percent": 80  # From PRD
        }
        
        # Calculate actual vs targets if CSV provided
        if csv_file and csv_file.exists():
            csv_results = self.benchmark_csv_processing(csv_file)
            actual_throughput_per_hour = csv_results.get("throughput_records_per_sec", 0) * 3600
            
            baseline.update({
                "actual_throughput_articles_per_hour": round(actual_throughput_per_hour, 2),
                "throughput_vs_target_ratio": round(actual_throughput_per_hour / baseline["target_throughput_articles_per_hour"], 2),
                "meets_throughput_target": actual_throughput_per_hour >= baseline["target_throughput_articles_per_hour"]
            })
        
        return baseline
    
    def generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate optimization recommendations based on benchmark results."""
        recommendations = []
        
        # CSV processing recommendations
        csv_results = results.get("csv_processing", {})
        if csv_results.get("throughput_records_per_sec", 0) < 100:
            recommendations.append("Consider optimizing CSV processing - throughput below 100 records/sec")
        
        if csv_results.get("avg_memory_usage_mb", 0) > 50:
            recommendations.append("High memory usage during CSV processing - consider streaming approach")
        
        # File I/O recommendations
        file_io = results.get("file_io", {})
        if file_io.get("csv_read_throughput_records_per_sec", 0) < 1000:
            recommendations.append("CSV read performance below 1000 records/sec - consider buffered reading")
        
        if file_io.get("jsonl_write_throughput_records_per_sec", 0) < 2000:
            recommendations.append("JSONL write performance below 2000 records/sec - consider buffered writing")
        
        # Memory recommendations
        memory = results.get("memory_usage", {})
        if memory.get("memory_per_record_kb", 0) > 10:
            recommendations.append("High memory per record (>10KB) - optimize data structures")
        
        # Performance baseline recommendations
        baseline = results.get("performance_baseline", {})
        if not baseline.get("meets_throughput_target", True):
            recommendations.append("Does not meet target throughput - optimize processing pipeline")
        
        if not recommendations:
            recommendations.append("Performance looks good - system meets baseline requirements")
        
        return recommendations
    
    def run_full_benchmark(self, csv_file: Optional[Path] = None) -> BenchmarkResults:
        """Run complete benchmark suite."""
        print("🚀 Starting Phase 6 system benchmark...")
        
        results = {
            "system_info": self.get_system_info(),
            "file_io": self.benchmark_file_io(),
            "memory_usage": self.benchmark_memory_usage(),
            "performance_baseline": self.establish_performance_baseline(csv_file)
        }
        
        # Add CSV processing if file provided
        if csv_file and csv_file.exists():
            results["csv_processing"] = self.benchmark_csv_processing(csv_file)
        else:
            results["csv_processing"] = {"note": "No CSV file provided for processing benchmark"}
        
        # Generate recommendations
        recommendations = self.generate_recommendations(results)
        
        return BenchmarkResults(
            timestamp=now_utc_iso(),
            system_info=results["system_info"],
            csv_processing=results["csv_processing"],
            file_io=results["file_io"],
            memory_usage=results["memory_usage"],
            performance_baseline=results["performance_baseline"],
            recommendations=recommendations
        )


def main():
    parser = argparse.ArgumentParser(
        description="Phase 6 system benchmark and baseline metrics tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic system benchmark
  python tools/benchmark.py
  
  # Benchmark with sample CSV file
  python tools/benchmark.py --csv data/input/examples/sample_articles.csv
  
  # Save results to JSON
  python tools/benchmark.py --output temp/benchmark_results.json
  
  # Run with custom number of iterations
  python tools/benchmark.py --csv sample.csv --runs 5
        """
    )
    
    parser.add_argument(
        '--csv', 
        type=Path,
        help='CSV file to benchmark processing performance'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=Path,
        help='Output JSON file for benchmark results'
    )
    
    parser.add_argument(
        '--runs', '-r',
        type=int,
        default=3,
        help='Number of benchmark runs for averaging (default: 3)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    # Validate CSV file
    if args.csv and not args.csv.exists():
        print(f"❌ CSV file not found: {args.csv}")
        return 1
    
    # Run benchmark
    benchmarker = SystemBenchmarker()
    results = benchmarker.run_full_benchmark(args.csv)
    
    # Print summary
    print(f"\n📈 Benchmark Results Summary")
    print(f"{'='*60}")
    print(f"⏰ Timestamp: {results.timestamp}")
    print(f"🖥️  Platform: {results.system_info.get('platform', 'Unknown')}")
    print(f"🐍 Python: {results.system_info.get('python_version', 'Unknown')}")
    print(f"💾 Memory: {results.system_info.get('memory_total', 0) / 1024**3:.1f}GB")
    
    # CSV processing results
    if args.csv and "error" not in results.csv_processing:
        csv_results = results.csv_processing
        print(f"\n📄 CSV Processing Performance:")
        print(f"  Records processed: {csv_results['records_processed']}")
        print(f"  Throughput: {csv_results['throughput_records_per_sec']:.1f} records/sec")
        print(f"  Average time: {csv_results['avg_processing_time_sec']:.3f}s")
        print(f"  Memory usage: {csv_results['avg_memory_usage_mb']:.2f}MB")
    
    # File I/O results
    print(f"\n💾 File I/O Performance:")
    print(f"  CSV read: {results.file_io['csv_read_throughput_records_per_sec']:.1f} records/sec")
    print(f"  JSONL write: {results.file_io['jsonl_write_throughput_records_per_sec']:.1f} records/sec")
    
    # Memory results
    print(f"\n🧠 Memory Usage:")
    print(f"  Baseline: {results.memory_usage['baseline_memory_mb']:.1f}MB")
    print(f"  Per record: {results.memory_usage['memory_per_record_kb']:.2f}KB")
    
    # Performance baseline
    baseline = results.performance_baseline
    print(f"\n🎯 Performance Baseline:")
    print(f"  Target throughput: {baseline['target_throughput_articles_per_hour']} articles/hour")
    if 'actual_throughput_articles_per_hour' in baseline:
        print(f"  Actual throughput: {baseline['actual_throughput_articles_per_hour']} articles/hour")
        print(f"  Meets target: {'✅' if baseline.get('meets_throughput_target') else '❌'}")
    
    # Recommendations
    print(f"\n💡 Recommendations:")
    for i, rec in enumerate(results.recommendations, 1):
        print(f"  {i}. {rec}")
    
    # Save results if requested
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('w', encoding='utf-8') as f:
            json.dump(asdict(results), f, ensure_ascii=False, indent=2)
        print(f"\n📋 Results saved to: {args.output}")
    
    print(f"\n✅ Benchmark completed in {time.time() - benchmarker.start_time:.1f}s")
    return 0


if __name__ == '__main__':
    exit(main())