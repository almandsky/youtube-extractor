"""Cut still frames out of a downloaded video with the bundled ffmpeg."""

import subprocess
from pathlib import Path

import imageio_ffmpeg

from .errors import ExtractorError


def _ffmpeg(*args: str) -> None:
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", *args]
    done = subprocess.run(command, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if done.returncode:
        raise ExtractorError(f"ffmpeg failed: {done.stderr.strip()[-500:]}")


def cut(video: Path, seconds: float, image: Path) -> bool:
    """Save the frame shown at `seconds`. False when the picture ends before that time."""
    image.parent.mkdir(parents=True, exist_ok=True)
    image.unlink(missing_ok=True)
    # -ss before -i jumps to the nearest keyframe, then decodes up to the exact time.
    # Without an explicit -pix_fmt, ffmpeg 9 fails instead of writing nothing when there is no frame left.
    _ffmpeg("-ss", f"{seconds:.3f}", "-i", str(video), "-frames:v", "1", "-pix_fmt", "yuvj420p", "-q:v", "2", str(image))
    return image.is_file()


def sheet(images: list[Path], out: Path) -> None:
    """Tile the images two per row, left to right then down, so one look compares them all."""
    inputs = [arg for image in images for arg in ("-i", str(image))]
    joined = "".join(f"[{i}:v]" for i in range(len(images))) + f"concat=n={len(images)}:v=1"
    fit = "scale=800:800:force_original_aspect_ratio=decrease:force_divisible_by=2"
    columns = min(len(images), 2)
    grid = f"tile={columns}x{(len(images) + 1) // 2}:padding=8:color=white"
    _ffmpeg(*inputs, "-filter_complex", f"{joined},{fit},{grid}", "-frames:v", "1", "-q:v", "3", str(out))
