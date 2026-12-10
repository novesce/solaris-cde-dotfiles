"""Read cumulative host CPU time and whole-disk I/O counters for the Front Panel."""

import json
from pathlib import Path
import time


def cpu_counters(stat_path):
    with stat_path.open() as stream:
        # Guest times are already included in the user and nice fields.
        times = [int(value) for value in stream.readline().split()[1:9]]
    return sum(times), times[3] + times[4]


def disk_counters(block_directory):
    counters = {}
    for device in block_directory.iterdir():
        try:
            # The physical drive already accounts for partitions and device-mapper
            # traffic. RAM-backed and loop devices do not represent disk I/O.
            if device.resolve().is_relative_to("/sys/devices/virtual/block"):
                continue
            fields = (device / "stat").read_text().split()
            counters[device.name] = int(fields[0]) + int(fields[4])
        except (OSError, IndexError, ValueError):
            # A device may disappear between reading the directory and its counters.
            continue
    return counters


if __name__ == "__main__":
    total, idle = cpu_counters(Path("/proc/stat"))
    disks = disk_counters(Path("/sys/block"))
    print(json.dumps({"time": time.monotonic(), "total": total, "idle": idle, "disks": disks}))
