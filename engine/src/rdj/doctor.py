"""`rdj doctor`: check that this machine can run the engine, with fixes for each problem."""

from __future__ import annotations

import platform
import shutil
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version

from rdj import audio
from rdj.config import Paths
from rdj.device import gpu_info

OK, WARN, FAIL = "ok  ", "warn", "FAIL"


def _pkg(name: str) -> str | None:
    try:
        return pkg_version(name)
    except PackageNotFoundError:
        return None


def run_doctor(paths: Paths, heavy: bool = True) -> int:
    """Print a checklist. Returns the number of FAIL items."""
    rows: list[tuple[str, str, str]] = []

    def add(status: str, item: str, detail: str) -> None:
        rows.append((status, item, detail))

    py = sys.version.split()[0]
    add(OK if sys.version_info[:2] >= (3, 11) else FAIL, "python", py)
    add(
        OK if audio.mp3_supported() else FAIL,
        "mp3 decode (libsndfile)",
        "" if audio.mp3_supported() else "upgrade soundfile",
    )
    add(
        OK if audio.opus_supported() else FAIL,
        "opus encode (libsndfile)",
        "" if audio.opus_supported() else "upgrade soundfile",
    )

    add(
        OK if paths.manifest.is_file() else FAIL,
        "songs root",
        f"{paths.songs_root}"
        + (
            ""
            if paths.manifest.is_file()
            else "  <- manifest.csv not found; set RDJ_SONGS_ROOT or --songs-root"
        ),
    )
    try:
        paths.library_root.mkdir(parents=True, exist_ok=True)
        probe = paths.library_root / ".write-probe"
        probe.write_text("ok")
        probe.unlink()
        free_gb = shutil.disk_usage(paths.library_root).free / 1024**3
        add(
            OK if free_gb > 20 else WARN,
            "library root",
            f"{paths.library_root}  ({free_gb:.0f} GB free)",
        )
    except OSError as exc:
        add(FAIL, "library root", f"{paths.library_root} not writable: {exc}")

    if str(paths.songs_root).startswith("/mnt/") and "microsoft" in platform.release().lower():
        add(
            WARN,
            "songs on Windows drive",
            "reading via /mnt/ is slow; copy songs into the WSL home folder for speed",
        )

    if heavy:
        torch_v = _pkg("torch")
        if not torch_v:
            add(FAIL, "torch", "not installed: uv sync --extra heavy --extra cu128")
        else:
            gpu = gpu_info()
            if gpu:
                add(OK, "gpu", f"{gpu['name']} ({gpu['vram_gb']} GB), torch {gpu['torch']}")
            else:
                add(
                    WARN,
                    "gpu",
                    f"torch {torch_v} sees no CUDA GPU; the heavy tier will run on CPU (very slow)",
                )
        for name in ("demucs", "whisperx"):
            v = _pkg(name)
            add(OK if v else FAIL, name, v or "not installed: uv sync --extra heavy --extra cu128")
        add(
            OK if shutil.which("nvidia-smi") else WARN,
            "nvidia-smi",
            ""
            if shutil.which("nvidia-smi")
            else "not on PATH (fine without a GPU; on WSL it comes from the Windows NVIDIA driver)",
        )

    width = max(len(r[1]) for r in rows)
    for status, item, detail in rows:
        print(f"[{status}] {item.ljust(width)}  {detail}")
    fails = sum(1 for r in rows if r[0] == FAIL)
    print(f"\n{fails} problem(s)." if fails else "\nAll required checks passed.")
    return fails
