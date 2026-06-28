from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.core.config import settings

OCR_PENDING = "PENDING"
OCR_PROCESSED = "PROCESSED"
OCR_FAILED = "FAILED"
OCR_SKIPPED = "SKIPPED"

SOURCE_TEXT_FILE = "TEXT_FILE"
SOURCE_PDF_TEXT = "PDF_TEXT"
SOURCE_IMAGE_OCR = "IMAGE_OCR"
SOURCE_FALLBACK = "FALLBACK"


@dataclass(frozen=True)
class OCRResult:
    extracted_text: str
    ocr_status: str
    ocr_error: str | None = None
    ocr_confidence: float | None = None
    extraction_source: str = SOURCE_FALLBACK


class OCRProvider(Protocol):
    def extract(self, path: str | Path, content_type: str | None = None) -> OCRResult: ...


class LocalOCRProvider:
    def extract(self, path: str | Path, content_type: str | None = None) -> OCRResult:
        file_path = Path(path)
        try:
            if not file_path.exists():
                return OCRResult("", OCR_FAILED, "File not found")

            suffix = file_path.suffix.lower()
            if suffix == ".txt" or content_type == "text/plain":
                return self._extract_txt(file_path)
            if suffix == ".pdf" or content_type == "application/pdf":
                return self._extract_pdf(file_path)
            if suffix in {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}:
                return self._extract_image(file_path)

            return OCRResult(
                "",
                OCR_SKIPPED,
                f"Unsupported file type: {suffix or content_type}",
                extraction_source=SOURCE_FALLBACK,
            )
        except Exception as exc:
            return OCRResult("", OCR_FAILED, str(exc), extraction_source=SOURCE_FALLBACK)

    def _extract_txt(self, path: Path) -> OCRResult:
        try:
            return OCRResult(
                path.read_text(encoding="utf-8", errors="replace"),
                OCR_PROCESSED,
                ocr_confidence=1.0,
                extraction_source=SOURCE_TEXT_FILE,
            )
        except Exception as exc:
            return OCRResult("", OCR_FAILED, str(exc), extraction_source=SOURCE_TEXT_FILE)

    def _extract_pdf(self, path: Path) -> OCRResult:
        try:
            import fitz  # type: ignore[import-not-found]
        except Exception:
            return OCRResult(
                "",
                OCR_SKIPPED,
                "PyMuPDF is not installed",
                extraction_source=SOURCE_PDF_TEXT,
            )

        try:
            text_parts: list[str] = []
            with fitz.open(path) as document:
                for page in document:
                    text_parts.append(page.get_text())
            text = "\n".join(text_parts).strip()
            if text:
                return OCRResult(
                    text,
                    OCR_PROCESSED,
                    ocr_confidence=0.98,
                    extraction_source=SOURCE_PDF_TEXT,
                )
            if settings.ocr_enable_tesseract:
                return self._extract_image(path)
            return OCRResult(
                "",
                OCR_SKIPPED,
                "No extractable PDF text and image OCR is disabled",
                extraction_source=SOURCE_FALLBACK,
            )
        except Exception as exc:
            return OCRResult("", OCR_FAILED, str(exc), extraction_source=SOURCE_PDF_TEXT)

    def _extract_image(self, path: Path) -> OCRResult:
        if not settings.ocr_enable_tesseract:
            return OCRResult(
                "",
                OCR_SKIPPED,
                "Image OCR is disabled",
                extraction_source=SOURCE_IMAGE_OCR,
            )
        try:
            import pytesseract  # type: ignore[import-not-found]
            from PIL import Image  # type: ignore[import-not-found]
        except Exception:
            return OCRResult(
                "",
                OCR_SKIPPED,
                "pytesseract or Pillow is not installed",
                extraction_source=SOURCE_IMAGE_OCR,
            )

        try:
            with Image.open(path) as image:
                text = pytesseract.image_to_string(image)
            return OCRResult(
                text.strip(),
                OCR_PROCESSED if text.strip() else OCR_SKIPPED,
                ocr_confidence=None,
                extraction_source=SOURCE_IMAGE_OCR,
            )
        except Exception as exc:
            return OCRResult("", OCR_FAILED, str(exc), extraction_source=SOURCE_IMAGE_OCR)


class AzureDocumentIntelligenceProvider:
    def extract(self, path: str | Path, content_type: str | None = None) -> OCRResult:
        if not (
            settings.azure_document_intelligence_endpoint
            and settings.azure_document_intelligence_key
        ):
            return LocalOCRProvider().extract(path, content_type)
        return OCRResult(
            "",
            OCR_SKIPPED,
            "Azure Document Intelligence integration is configured as a production placeholder",
            extraction_source=SOURCE_FALLBACK,
        )


def get_ocr_provider() -> OCRProvider:
    if settings.ocr_engine.lower() == "azure":
        return AzureDocumentIntelligenceProvider()
    return LocalOCRProvider()


def extract_text_from_file(path: str | Path, content_type: str | None = None) -> OCRResult:
    return get_ocr_provider().extract(path, content_type)
