import asyncio
import os
import re

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

WORKSPACE_ROOT = BASE_DIR / "storage" / "workspaces"


class GitManagerError(Exception):
    pass


class GitManager:

    def __init__(self):
        WORKSPACE_ROOT.mkdir(
            parents=True,
            exist_ok=True
        )

    def get_repository_path(self, user_id, full_name):
        parts = full_name.split("/")

        if len(parts) != 2:
            raise GitManagerError(
                "Format repository tidak valid."
            )

        owner, repository = parts

        pattern = r"^[A-Za-z0-9_.-]+$"

        if not re.fullmatch(pattern, owner):
            raise GitManagerError(
                "Nama owner tidak valid."
            )

        if not re.fullmatch(pattern, repository):
            raise GitManagerError(
                "Nama repository tidak valid."
            )

        if owner in (".", "..") or repository in (".", ".."):
            raise GitManagerError(
                "Path repository tidak valid."
            )

        user_root = (
            WORKSPACE_ROOT / str(user_id) / "repositories"
        ).resolve()

        user_root.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = (
            user_root / f"{owner}__{repository}"
        ).resolve()

        if not destination.is_relative_to(user_root):
            raise GitManagerError(
                "Akses workspace ditolak."
            )

        return destination

    async def clone_repository(
        self,
        user_id,
        full_name,
        token
    ):
        if not token:
            raise GitManagerError(
                "GitHub token tidak tersedia."
            )

        destination = self.get_repository_path(
            user_id,
            full_name
        )

        if destination.exists():
            if (destination / ".git").is_dir():
                return {
                    "path": str(destination),
                    "already_cloned": True
                }

            raise GitManagerError(
                "Direktori tujuan sudah ada "
                "dan bukan repository Git."
            )

        owner, repository = full_name.split("/")

        repository_url = (
            f"https://github.com/{owner}/{repository}.git"
        )

        askpass = (
            destination.parent /
            f".askpass_{user_id}.sh"
        )

        askpass_code = """#!/bin/sh
case "$1" in
    *Username*)
        printf '%s\\n' 'x-access-token'
        ;;
    *Password*)
        printf '%s\\n' "$SANN404_GITHUB_TOKEN"
        ;;
    *)
        exit 1
        ;;
esac
"""

        try:
            askpass.write_text(
                askpass_code,
                encoding="utf-8"
            )

            os.chmod(askpass, 0o700)

            env = os.environ.copy()

            env["GIT_ASKPASS"] = str(askpass)
            env["GIT_TERMINAL_PROMPT"] = "0"
            env["SANN404_GITHUB_TOKEN"] = token

            process = await asyncio.create_subprocess_exec(
                "git",
                "clone",
                "--progress",
                "--",
                repository_url,
                str(destination),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=900
                )

            except asyncio.TimeoutError:
                process.kill()
                await process.wait()

                raise GitManagerError(
                    "Clone timeout setelah 15 menit."
                )

            if process.returncode != 0:
                error = stderr.decode(
                    "utf-8",
                    errors="replace"
                )

                if destination.exists():
                    import shutil
                    shutil.rmtree(destination)

                raise GitManagerError(
                    "Git clone gagal:\n" + error[-1500:]
                )

            return {
                "path": str(destination.resolve()),
                "already_cloned": False
            }

        except FileNotFoundError:
            raise GitManagerError(
                "Git belum terpasang. "
                "Install Git terlebih dahulu."
            )

        finally:
            try:
                askpass.unlink(missing_ok=True)
            except OSError:
                pass
