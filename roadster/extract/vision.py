"""Optional vision helper.

A vision-proposed value is accepted only when the same characters are present in
the OCR read of the same region (ARCHITECTURE-TARGET S4-D vision rule). This
module is off by default: no vision model is shipped or invoked at runtime.
"""


def corroborated(vision_value: str | None, ocr_value: str | None) -> bool:
    if not vision_value or not ocr_value:
        return False
    return vision_value.strip().casefold() == ocr_value.strip().casefold()
