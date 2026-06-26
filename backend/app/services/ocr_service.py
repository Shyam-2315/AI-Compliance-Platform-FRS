from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OCRResult:
    extracted_text: str
    ocr_status: str
    ocr_error: str | None = None


def extract_text_from_file(path: str | Path, content_type: str | None = None) -> OCRResult:
    file_path = Path(path)
    try:
        if not file_path.exists():
            return OCRResult("", "FAILED", "File not found")

        suffix = file_path.suffix.lower()
        if suffix == ".txt" or content_type == "text/plain":
            return _extract_txt(file_path)
        if suffix == ".pdf" or content_type == "application/pdf":
            return _extract_pdf(file_path)
        if suffix in {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}:
            return _extract_image(file_path)

        return OCRResult("", "UNSUPPORTED", f"Unsupported file type: {suffix or content_type}")
    except Exception as exc:
        return OCRResult("", "FAILED", str(exc))


def _extract_txt(path: Path) -> OCRResult:
    try:
        return OCRResult(path.read_text(encoding="utf-8", errors="replace"), "SUCCESS")
    except Exception as exc:
        return OCRResult("", "FAILED", str(exc))


def _extract_pdf(path: Path) -> OCRResult:
    try:
        import fitz  # type: ignore[import-not-found]
    except Exception:
        return OCRResult("", "SKIPPED", "PyMuPDF is not installed")

    try:
        text_parts: list[str] = []
        with fitz.open(path) as document:
            for page in document:
                text_parts.append(page.get_text())
        return OCRResult("\n".join(text_parts).strip(), "SUCCESS")
    except Exception as exc:
        return OCRResult("", "FAILED", str(exc))


def _extract_image(path: Path) -> OCRResult:
    try:
        import pytesseract  # type: ignore[import-not-found]
        from PIL import Image  # type: ignore[import-not-found]
    except Exception:
        return OCRResult("", "SKIPPED", "pytesseract or Pillow is not installed")

    try:
        with Image.open(path) as image:
            text = pytesseract.image_to_string(image)
        return OCRResult(text.strip(), "SUCCESS")
    except Exception as exc:
        return OCRResult("", "FAILED", str(exc))
