"""
PDF Parser Service
Extracts text content from PDF files using pdfplumber.
"""

import logging

try:
    import pdfplumber
except ImportError:
    pdfplumber = None
    logging.warning("pdfplumber is not installed. Install it with: pip install pdfplumber")

logger = logging.getLogger(__name__)


def extract_text_from_pdf(filepath: str) -> str:
    """
    Extract text from a PDF file using pdfplumber.

    Args:
        filepath: Path to the PDF file.

    Returns:
        Cleaned text string extracted from all pages of the PDF.
        Returns an empty string if an error occurs or pdfplumber is not installed.
    """
    if pdfplumber is None:
        logger.error("pdfplumber is not installed. Cannot extract text from PDF.")
        return ""

    try:
        extracted_pages = []

        with pdfplumber.open(filepath) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        extracted_pages.append(page_text.strip())
                    else:
                        logger.debug(f"Page {page_number}: No text extracted (may be image-based).")
                except Exception as page_error:
                    logger.warning(f"Error extracting text from page {page_number}: {page_error}")
                    continue

        if not extracted_pages:
            logger.warning(f"No text could be extracted from '{filepath}'. The PDF may be image-based.")
            return ""

        raw_text = "\n\n".join(extracted_pages)

        # Clean the extracted text
        cleaned_text = _clean_text(raw_text)

        logger.info(f"Successfully extracted {len(cleaned_text)} characters from '{filepath}' ({len(extracted_pages)} pages).")
        return cleaned_text

    except FileNotFoundError:
        logger.error(f"PDF file not found: '{filepath}'")
        return ""
    except Exception as e:
        logger.error(f"Unexpected error while extracting text from '{filepath}': {e}")
        return ""


def _clean_text(text: str) -> str:
    """
    Clean extracted text by normalizing whitespace and removing artifacts.

    Args:
        text: Raw extracted text.

    Returns:
        Cleaned text string.
    """
    if not text:
        return ""

    # Replace multiple consecutive newlines with double newline
    import re
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Replace multiple spaces with single space (but preserve newlines)
    text = re.sub(r'[^\S\n]+', ' ', text)

    # Remove leading/trailing whitespace from each line
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)

    # Remove leading/trailing whitespace from the whole text
    text = text.strip()

    return text
