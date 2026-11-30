"""Thin wrapper around the adb command line (Android platform-tools)."""

from __future__ import annotations

import shutil
import subprocess


class AdbError(RuntimeError):
    """adb is missing, timed out, or returned an error."""


class Adb:
    def __init__(self, serial: str | None = None, adb_bin: str = "adb", timeout: float = 60.0):
        self.serial = serial
        self.adb_bin = adb_bin
        self.timeout = timeout

    def base_cmd(self) -> list[str]:
        cmd = [self.adb_bin]
        if self.serial:
            cmd += ["-s", self.serial]
        return cmd

    def available(self) -> bool:
        return shutil.which(self.adb_bin) is not None

    def run(self, *args: str, check: bool = True) -> str:
        if not self.available():
            raise AdbError(
                f"'{self.adb_bin}' not found on PATH. Install Android platform-tools "
                "and set ADB if it is not on PATH."
            )
        try:
            proc = subprocess.run(
                self.base_cmd() + list(args),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise AdbError(f"adb {' '.join(args)} timed out after {self.timeout} s") from exc
        if check and proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            raise AdbError(f"adb {' '.join(args)} failed: {detail}")
        return proc.stdout

    def shell(self, command: str) -> str:
        return self.run("shell", command)

    def getprop(self, name: str) -> str:
        return self.shell(f"getprop {name}").strip()
