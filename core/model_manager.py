import json
from pathlib import Path


class ModelManager:
    def __init__(self):
        self.cache_file = Path("storage/model_cache.json")
        self.cache_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def parse_session(self, session):
        models = session.get("models", {})
        config_options = session.get(
            "configOptions", []
        )

        available_models = models.get(
            "availableModels", []
        )

        model_config = next(
            (
                item for item in config_options
                if item.get("id") == "model"
            ),
            {}
        )

        thought_config = next(
            (
                item for item in config_options
                if item.get("id") == "thought_level"
            ),
            {}
        )

        result = {
            "models": available_models,
            "current_model": models.get(
                "currentModelId"
            ),
            "model_options": model_config.get(
                "options", []
            ),
            "current_thought": thought_config.get(
                "currentValue"
            ),
            "thought_options": thought_config.get(
                "options", []
            ),
            "synced_at": __import__("datetime")
                .datetime.now()
                .isoformat()
        }

        self.save(result)

        return result

    def save(self, data):
        self.cache_file.write_text(
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

    def load(self):
        if not self.cache_file.exists():
            return None

        return json.loads(
            self.cache_file.read_text(
                encoding="utf-8"
            )
        )
