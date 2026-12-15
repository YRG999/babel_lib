"""Free disk space checks, run before a download starts writing large files."""

import os
import shutil

GB = 1024 ** 3


class LowDiskSpace(Exception):
    """The disk has less free space than a download is expected to need."""


def free_gb(path: str) -> float:
    """Return the free space, in GB, on the disk that holds path.

    path may not exist yet (an output folder about to be made): the nearest
    existing parent folder is checked instead, which is on the same disk.
    """
    path = os.path.abspath(path)
    while not os.path.exists(path):
        parent = os.path.dirname(path)
        if parent == path:
            break
        path = parent
    return shutil.disk_usage(path).free / GB


def require_free_space(path: str, need_gb: float, what: str) -> float:
    """Raise LowDiskSpace if the disk that holds path has less than need_gb free.

    what names the download in the message ("this VOD", "the live chat").
    Returns the free space in GB when there is enough.
    """
    free = free_gb(path)
    if free < need_gb:
        raise LowDiskSpace(
            f"Only {free:.1f} GB free on the disk that holds {os.path.abspath(path)}; "
            f"{what} needs about {need_gb:.0f} GB. Free up space or move finished "
            "downloads off this disk, then run the command again."
        )
    return free
