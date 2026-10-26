"""Low-overhead CPU and memory sampling for a shared CPU host.

Job RSS sums worker/parent resident sets and can double-count shared pages.
Host utilization includes workloads belonging to other users.
"""
from __future__ import annotations

import csv
import json
import os
import statistics
import threading
import time
from pathlib import Path

import psutil

FIELDS = (
    "elapsed_seconds", "process_count", "job_rss_mib",
    "job_cpu_cores", "host_cpu_percent", "host_memory_used_percent",
    "host_memory_available_gib",
)


class ResourceMonitor:
    def __init__(self, interval: float = 2.0):
        if interval <= 0:
            raise ValueError("Sampling interval must be positive")
        self.interval = interval
        self.root = psutil.Process(os.getpid())
        self.start_at = None
        self.last_at = None
        self.last_cpu = {}
        self.samples = []
        self.worker_reports = []
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self.start_at = time.monotonic()
        self.last_at = self.start_at
        psutil.cpu_percent(interval=None)
        self._thread = threading.Thread(target=self._loop, name="rq0-resource-monitor", daemon=True)
        self._thread.start()
        return self

    def _loop(self):
        while not self._stop.is_set():
            self.sample()
            self._stop.wait(self.interval)

    def sample(self):
        now = time.monotonic()
        previous = self.last_at
        current_cpu = {}
        rss = 0
        cpu_delta = 0.0
        live = 0
        try:
            processes = [self.root, *self.root.children(recursive=True)]
        except psutil.Error:
            processes = [self.root]
        for proc in processes:
            try:
                if not proc.is_running():
                    continue
                key = (proc.pid, proc.create_time())
                t = proc.cpu_times()
                cpu = float(t.user + t.system)
                if key in self.last_cpu:
                    cpu_delta += max(cpu - self.last_cpu[key], 0)
                current_cpu[key] = cpu
                rss += proc.memory_info().rss
                live += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        self.last_cpu = current_cpu
        self.last_at = now
        mem = psutil.virtual_memory()
        dt = now - previous
        self.samples.append({
            "elapsed_seconds": round(now - self.start_at, 3),
            "process_count": live,
            "job_rss_mib": round(rss / 2**20, 3),
            "job_cpu_cores": round(cpu_delta / dt, 3) if dt > 0 else 0.0,
            "host_cpu_percent": float(psutil.cpu_percent(interval=None)),
            "host_memory_used_percent": float(mem.percent),
            "host_memory_available_gib": round(mem.available / 2**30, 3),
        })

    def record_worker(self, cpu_seconds, peak_rss_mib):
        self.worker_reports.append({
            "cpu_seconds": float(cpu_seconds),
            "peak_rss_mib": float(peak_rss_mib),
        })

    def finish(self, dest: Path, *, parent_cpu_seconds: float, parallel_workers: int):
        if self._thread is not None:
            self._stop.set()
            self._thread.join()
            self._thread = None
        dest.mkdir(parents=True, exist_ok=True)
        with (dest / "resource_timeseries.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(self.samples)

        def metric(column, reduction, default=0.0):
            values = [float(row[column]) for row in self.samples]
            return round(float(reduction(values)), 4) if values else default

        record = {
            "sample_interval_seconds": self.interval,
            "sample_count": len(self.samples),
            "workers_requested": parallel_workers,
            "wall_seconds": round(time.monotonic() - self.start_at, 3),
            "job_rss_mib_avg_sampled": metric("job_rss_mib", statistics.mean),
            "job_rss_mib_peak_sampled": metric("job_rss_mib", max),
            "job_cpu_cores_avg_sampled": metric("job_cpu_cores", statistics.mean),
            "job_cpu_cores_peak_sampled": metric("job_cpu_cores", max),
            "host_cpu_percent_avg_sampled": metric("host_cpu_percent", statistics.mean),
            "host_cpu_percent_peak_sampled": metric("host_cpu_percent", max),
            "host_memory_used_percent_avg_sampled": metric("host_memory_used_percent", statistics.mean),
            "host_memory_used_percent_peak_sampled": metric("host_memory_used_percent", max),
            "host_memory_available_gib_min_sampled": metric("host_memory_available_gib", min),
            "host_memory_available_gib_avg_sampled": metric("host_memory_available_gib", statistics.mean),
            "worker_cpu_seconds_total": round(sum(r["cpu_seconds"] for r in self.worker_reports), 3),
            "parent_cpu_seconds": round(float(parent_cpu_seconds), 3),
            # With --workers=1 run_group executes in the parent, so those
            # group CPU-seconds overlap the parent's CPU accounting.
            "job_cpu_seconds_total_reported": round(
                parent_cpu_seconds if parallel_workers == 1 else
                sum(r["cpu_seconds"] for r in self.worker_reports) + parent_cpu_seconds,
                3,
            ),
            "worker_cpu_seconds_in_parent": parallel_workers == 1,
            "worker_peak_rss_mib_max_reported": round(
                max((r["peak_rss_mib"] for r in self.worker_reports), default=0.0), 3
            ),
            "worker_reports_received": len(self.worker_reports),
            "definitions": {
                "job_cpu_cores": "Sampled cumulative process CPU time divided by elapsed wall time, in CPU-core equivalents.",
                "job_rss_mib": "Sum of RSS of parent and descendants; shared pages can be counted multiple times.",
                "host_cpu_percent": "Entire host, including other users and jobs; 100% means all logical CPUs busy.",
                "host_memory_available_gib": "Available physical host memory, including memory reclaimable by the kernel.",
                "sampled_peak": "Maximum sampled value; short-lived peaks may be missed.",
                "reported_worker_peak": "Maximum per-worker ru_maxrss (Linux), not simultaneous aggregate peak.",
            },
        }
        (dest / "resource_summary.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        return record
