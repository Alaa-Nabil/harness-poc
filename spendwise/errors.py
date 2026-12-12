class ValidationError(Exception):
    """Carries a list of {"path": ..., "message": ...} (the API's 400 body, AC-9.4)."""

    def __init__(self, errors):
        super().__init__("; ".join(e["message"] for e in errors))
        self.errors = errors

    @classmethod
    def one(cls, path, message):
        return cls([{"path": path, "message": message}])
