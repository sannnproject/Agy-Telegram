from pathlib import Path


class WorkspaceManager:
    def __init__(self, workspace_root="storage/workspaces"):
        self.root = Path(workspace_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def get_workspace(self, user_id):
        workspace = (self.root / str(user_id)).resolve()

        if not workspace.is_relative_to(self.root):
            raise PermissionError("Invalid workspace path")

        workspace.mkdir(parents=True, exist_ok=True)
        return workspace

    def resolve_path(self, user_id, relative_path="."):
        workspace = self.get_workspace(user_id)
        target = (workspace / relative_path).resolve()

        if not target.is_relative_to(workspace):
            raise PermissionError("Access outside workspace denied")

        return target

    def list_files(self, user_id, relative_path="."):
        target = self.resolve_path(user_id, relative_path)

        if not target.is_dir():
            raise NotADirectoryError(str(target))

        result = []

        for item in sorted(target.iterdir()):
            result.append({
                "name": item.name,
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else 0
            })

        return result

    def read_file(self, user_id, relative_path):
        target = self.resolve_path(user_id, relative_path)

        if not target.is_file():
            raise FileNotFoundError(str(target))

        return target.read_text(encoding="utf-8")

    def write_file(self, user_id, relative_path, content):
        target = self.resolve_path(user_id, relative_path)

        if target.is_symlink():
            raise PermissionError("Symbolic links are not allowed")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        return str(target)

    def create_directory(self, user_id, relative_path):
        target = self.resolve_path(user_id, relative_path)
        target.mkdir(parents=True, exist_ok=True)

        return str(target)

    def delete_file(self, user_id, relative_path):
        target = self.resolve_path(user_id, relative_path)

        if target.is_symlink() or not target.is_file():
            raise PermissionError("Only regular files can be deleted")

        target.unlink()
        return True
