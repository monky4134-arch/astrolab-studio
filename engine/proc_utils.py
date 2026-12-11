"""
Centralized Windows silent subprocess utilities (engine/proc_utils.py).
Eliminates flashing CMD/PowerShell console windows across both direct subprocess
calls and third-party libraries (moviepy, imageio_ffmpeg, playwright, etc.).
"""
import subprocess
import sys

_PATCHED = False


def silent_popen_kwargs() -> dict:
    """Return kwargs to hide console windows on Windows (no-op on other OSes)."""
    if sys.platform != "win32":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    return {
        "creationflags": subprocess.CREATE_NO_WINDOW,
        "startupinfo": si,
    }


def install_silent_subprocess_patch() -> None:
    """
    Safe, idempotent Windows-only wrapper around subprocess.Popen so third-party
    libraries (moviepy, imageio, playwright, etc.) never flash visible console windows.
    """
    global _PATCHED
    if _PATCHED or sys.platform != "win32":
        return

    orig_popen = subprocess.Popen

    class _SilentPopen(orig_popen):
        def __init__(self, *args, **kwargs):
            kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
            if kwargs.get("startupinfo") is None:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                kwargs["startupinfo"] = si
            super().__init__(*args, **kwargs)

    subprocess.Popen = _SilentPopen
    _PATCHED = True
