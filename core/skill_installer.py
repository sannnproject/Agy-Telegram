import asyncio
import os
import re
import shutil
import tempfile

from pathlib import Path
from urllib.parse import urlparse, unquote


class SkillInstaller:

    MAX_FILES = 300
    MAX_SIZE = 20 * 1024 * 1024
    MAX_DEPTH = 6

    def __init__(self):
        self.skills_dir = (
            Path.home()
            / ".gemini"
            / "config"
            / "skills"
        )

        self.skills_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def parse_github_url(self, url):
        parsed = urlparse(url)

        if parsed.hostname != "github.com":
            raise ValueError(
                "Hanya repository GitHub yang didukung."
            )

        parts = [
            unquote(part)
            for part in parsed.path.strip("/").split("/")
            if part
        ]

        if len(parts) < 2:
            raise ValueError(
                "URL repository GitHub tidak valid."
            )

        owner = parts[0]
        repo = parts[1].removesuffix(".git")

        if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner):
            raise ValueError("Nama owner tidak valid.")

        if not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
            raise ValueError("Nama repository tidak valid.")

        clone_url = (
            f"https://github.com/{owner}/{repo}.git"
        )

        branch = None
        subpath = None

        if len(parts) >= 4 and parts[2] == "tree":
            branch = parts[3]

            if len(parts) > 4:
                subpath = "/".join(parts[4:])

        return clone_url, branch, subpath

    async def clone_repository(
        self,
        url,
        destination,
        branch=None
    ):
        command = [
            "git",
            "clone",
            "--depth",
            "1",
        ]

        if branch:
            command.extend([
                "--single-branch",
                "--branch",
                branch
            ])

        command.extend([
            url,
            str(destination)
        ])

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=180
            )

        except asyncio.TimeoutError:
            process.kill()
            await process.wait()

            raise RuntimeError(
                "Clone repository melebihi batas waktu."
            )

        if process.returncode != 0:
            error = stderr.decode(
                errors="replace"
            )

            raise RuntimeError(
                "Git clone gagal:\n" + error[-1500:]
            )

    def discover_skills(self, root):
        discovered = []

        ignored = {
            ".git",
            "node_modules",
            "dist",
            "build",
            "__pycache__",
            ".next"
        }

        for current, directories, files in os.walk(root):

            current_path = Path(current)

            try:
                depth = len(
                    current_path.relative_to(root).parts
                )
            except ValueError:
                continue

            if depth > self.MAX_DEPTH:
                directories.clear()
                continue

            directories[:] = [
                directory
                for directory in directories
                if directory not in ignored
            ]

            if "SKILL.md" in files:
                discovered.append(
                    current_path
                )

        return discovered

    def validate_skill(self, skill_dir):
        if skill_dir.is_symlink():
            raise ValueError(
                "Folder skill tidak boleh berupa symlink."
            )

        skill_file = skill_dir / "SKILL.md"

        if not skill_file.is_file():
            raise ValueError(
                "SKILL.md tidak ditemukan."
            )

        content = skill_file.read_text(
            encoding="utf-8"
        )

        if len(content) > 1024 * 1024:
            raise ValueError(
                "SKILL.md terlalu besar."
            )

        if not content.startswith("---"):
            raise ValueError(
                "SKILL.md tidak memiliki YAML frontmatter."
            )

        parts = content.split("---", 2)

        if len(parts) < 3:
            raise ValueError(
                "Frontmatter SKILL.md tidak lengkap."
            )

        metadata = parts[1]

        name_match = re.search(
            r"(?m)^name:\s*[\"']?([a-z0-9-]+)[\"']?\s*$",
            metadata
        )

        description_match = re.search(
            r"(?m)^description:\s*(.+)$",
            metadata
        )

        if not name_match:
            raise ValueError(
                "Metadata name tidak valid."
            )

        if not description_match:
            raise ValueError(
                "Metadata description tidak ditemukan."
            )

        name = name_match.group(1)

        if len(name) > 64:
            raise ValueError(
                "Nama skill melebihi 64 karakter."
            )

        file_count = 0
        total_size = 0

        for current, directories, files in os.walk(skill_dir):

            for directory in directories:
                path = Path(current) / directory

                if path.is_symlink():
                    raise ValueError(
                        "Skill mengandung symlink."
                    )

            for filename in files:
                path = Path(current) / filename

                if path.is_symlink():
                    raise ValueError(
                        "Skill mengandung symlink."
                    )

                file_count += 1
                total_size += path.stat().st_size

                if file_count > self.MAX_FILES:
                    raise ValueError(
                        "Jumlah file skill terlalu banyak."
                    )

                if total_size > self.MAX_SIZE:
                    raise ValueError(
                        "Ukuran skill melebihi batas 20 MB."
                    )

        return name

    def install_skill(self, source):
        name = self.validate_skill(source)

        destination = self.skills_dir / name

        if destination.exists():
            raise FileExistsError(
                f"Skill '{name}' sudah terpasang."
            )

        temp_dir = Path(
            tempfile.mkdtemp(
                prefix=".skill-install-",
                dir=self.skills_dir
            )
        )

        try:
            staged = temp_dir / name

            shutil.copytree(
                source,
                staged,
                ignore=shutil.ignore_patterns(
                    ".git"
                )
            )

            os.replace(
                staged,
                destination
            )

        finally:
            shutil.rmtree(
                temp_dir,
                ignore_errors=True
            )

        return {
            "name": name,
            "path": str(destination)
        }

    async def install_from_github(self, url):
        clone_url, branch, subpath = (
            self.parse_github_url(url)
        )

        with tempfile.TemporaryDirectory(
            prefix="sann404-skill-"
        ) as temporary:

            repo_dir = (
                Path(temporary) / "repository"
            )

            await self.clone_repository(
                clone_url,
                repo_dir,
                branch
            )

            search_root = repo_dir

            if subpath:
                search_root = (
                    repo_dir / subpath
                ).resolve()

                try:
                    search_root.relative_to(
                        repo_dir.resolve()
                    )
                except ValueError:
                    raise ValueError(
                        "Subpath repository tidak valid."
                    )

                if not search_root.is_dir():
                    raise ValueError(
                        "Folder skill tidak ditemukan."
                    )

            skill_folders = self.discover_skills(
                search_root
            )

            if not skill_folders:
                raise ValueError(
                    "Repository tidak memiliki SKILL.md."
                )

            installed = []
            skipped = []

            for folder in skill_folders:

                try:
                    result = self.install_skill(
                        folder
                    )

                    installed.append(result)

                except FileExistsError as error:
                    skipped.append(str(error))

                except Exception as error:
                    skipped.append(
                        f"{folder.name}: {error}"
                    )

            return {
                "installed": installed,
                "skipped": skipped,
                "total_found": len(skill_folders)
            }
