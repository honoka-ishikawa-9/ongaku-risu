
class OngakuException(Exception):
    """Business-related exception with translated error message."""

    def __init__(self, message: str = "", *args) -> None:
        super().__init__(*args)

        self.message = message



