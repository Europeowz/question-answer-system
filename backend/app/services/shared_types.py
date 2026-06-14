from dataclasses import dataclass


@dataclass
class Paragraph:
    text: str
    style: str  # heading | body | list_item
    page: int | None = None
