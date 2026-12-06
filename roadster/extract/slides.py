"""Extract local presentation text with slide references."""

from pathlib import Path

from pptx import Presentation


def extract_slide_text(path: Path) -> tuple[tuple[int, str], ...]:
    presentation = Presentation(str(path))
    return tuple(
        (number, shape.text)
        for number, slide in enumerate(presentation.slides, 1)
        for shape in slide.shapes
        if shape.has_text_frame and shape.text
    )
