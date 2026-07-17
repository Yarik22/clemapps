class TTSBackend:
    @staticmethod
    def discover(models_dir: str) -> list[dict]:
        raise NotImplementedError

    def __init__(self, model_info: dict):
        self.model_info = model_info

    def speak(self, text: str, output_path: str) -> float:
        raise NotImplementedError

    def close(self):
        pass
