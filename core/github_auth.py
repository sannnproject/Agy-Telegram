import json
import os

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

STORAGE_DIR = BASE_DIR / "storage" / "github"
TOKEN_FILE = STORAGE_DIR / "tokens.json"


class GitHubAuth:
    def __init__(self):
        STORAGE_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        try:
            os.chmod(STORAGE_DIR, 0o700)
        except OSError:
            pass

        self._ensure_file()

    def _ensure_file(self):
        if not TOKEN_FILE.exists():
            self._save({})

        try:
            os.chmod(TOKEN_FILE, 0o600)
        except OSError:
            pass

    def _load(self):
        try:
            return json.loads(
                TOKEN_FILE.read_text(
                    encoding="utf-8"
                )
            )
        except (json.JSONDecodeError, OSError):
            return {}

    def _save(self, data):
        temporary = TOKEN_FILE.with_suffix(".tmp")

        try:
            fd = os.open(
                str(temporary),
                os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                0o600
            )

            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(
                    data,
                    file,
                    indent=2
                )

            os.chmod(temporary, 0o600)
            temporary.replace(TOKEN_FILE)
            os.chmod(TOKEN_FILE, 0o600)

        finally:
            if temporary.exists():
                temporary.unlink()

    def save_token(self, user_id, token):
        if not token or not isinstance(token, str):
            raise ValueError("Token tidak valid.")

        token = token.strip()

        if not token.startswith("ghp_"):
            raise ValueError(
                "Gunakan GitHub Personal Access Token Classic."
            )

        data = self._load()

        data[str(user_id)] = {
            "token": token
        }

        self._save(data)

    def get_token(self, user_id):
        data = self._load()

        account = data.get(str(user_id))

        if not account:
            return None

        return account.get("token")

    def is_connected(self, user_id):
        return self.get_token(user_id) is not None

    def remove_token(self, user_id):
        data = self._load()
        user_id = str(user_id)

        if user_id not in data:
            return False

        del data[user_id]

        self._save(data)

        return True

    def get_connected_users(self):
        return list(self._load().keys())
