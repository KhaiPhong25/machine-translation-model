"""Lightweight nvidia-smi sampler for training utilization metadata"""

from __future__ import annotations

import statistics
import subprocess
import threading


class GpuMonitor:
    def __init__(self, interval_seconds: float = 5.0):
        self.interval_seconds = interval_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._samples: list[tuple[float, float, float]] = []

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> dict:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self.interval_seconds + 2)
        if not self._samples:
            return {"samples": 0}
        utilization = [sample[0] for sample in self._samples]
        memory_mib = [sample[1] for sample in self._samples]
        power_watts = [sample[2] for sample in self._samples]
        return {
            "samples": len(self._samples),
            "gpu_utilization_mean_pct": statistics.fmean(utilization),
            "gpu_utilization_max_pct": max(utilization),
            "memory_used_max_mib": max(memory_mib),
            "power_draw_mean_watts": statistics.fmean(power_watts),
            "power_draw_max_watts": max(power_watts),
        }

    def _run(self) -> None:
        command = [
            "nvidia-smi",
            "--query-gpu=utilization.gpu,memory.used,power.draw",
            "--format=csv,noheader,nounits",
        ]
        while not self._stop.is_set():
            try:
                output = subprocess.check_output(
                    command, text=True, timeout=10
                ).splitlines()[0]
                values = tuple(float(value.strip()) for value in output.split(","))
                if len(values) == 3:
                    self._samples.append(values)
            except (OSError, ValueError, subprocess.SubprocessError, IndexError):
                pass
            self._stop.wait(self.interval_seconds)
