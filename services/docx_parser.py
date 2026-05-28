"""
DOCX Parser Service
Extracts text content from DOCX files using python-docx.
"""

import logging

try:
    from docx import Document
except ImportError:
    Document = None
    logging.warning("python-docx is not installed. Install it with: pip install python-docx")

logger = logging.getLogger(__name__)


def extract_text_from_docx(filepath: str) -> str:
    """
    Extract text from a DOCX file using python-docx.

    Extracts text from all paragraphs and tables in the document.

    Args:
        filepath: Path to the DOCX file.

    Returns:
        Cleaned text string extracted from the DOCX file.
        Returns an empty string if an error occurs or python-docx is not installed.
    """
    if Document is None:
        logger.error("python-docx is not installed. Cannot extract text from DOCX.")
        return ""

    try:
        doc = Document(filepath)
        extracted_parts = []

        # Extract text from paragraphs
        paragraph_texts = _extract_paragraphs(doc)
        if paragraph_texts:
            extracted_parts.append(paragraph_texts)

        # Extract text from tables
        table_texts = _extract_tables(doc)
        if table_texts:
            extracted_parts.append(table_texts)

        if not extracted_parts:
            logger.warning(f"No text could be extracted from '{filepath}'.")
            return ""

        raw_text = "\n\n".join(extracted_parts)
        cleaned_text = _clean_text(raw_text)

        logger.info(f"Successfully extracted {len(cleaned_text)} characters from '{filepath}'.")
        return cleaned_text

    except FileNotFoundError:
        logger.error(f"DOCX file not found: '{filepath}'")
        return ""
    except Exception as e:
        logger.error(f"Unexpected error while extracting text from '{filepath}': {e}")
        return ""


def _extract_paragraphs(doc) -> str:
    """
    Extract text from all paragraphs in the document.

    Args:
        doc: A python-docx Document object.

    Returns:
        Concatenated paragraph text.
    """
    paragraphs = []
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            paragraphs.append(text)

    return "\n".join(paragraphs)


def _extract_tables(doc) -> str:
    """
    Extract text from all tables in the document.

    Args:
        doc: A python-docx Document object.

    Returns:
        Concatenated table text, with cells separated by tabs and rows by newlines.
    """
    table_texts = []

    for table_index, table in enumerate(doc.tables, start=1):
        rows_text = []
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    cells.append(cell_text)
            if cells:
                rows_text.append("\t".join(cells))

        if rows_text:
            table_texts.append("\n".join(rows_text))
            logger.debug(f"Extracted {len(rows_text)} rows from table {table_index}.")

    return "\n\n".join(table_texts)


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

    import re

    # Replace multiple consecutive newlines with double newline
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Replace multiple spaces/tabs with single space (preserve newlines)
    text = re.sub(r'[^\S\n]+', ' ', text)

    # Remove leading/trailing whitespace from each line
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)

    # Remove leading/trailing whitespace from the whole text
    text = text.strip()

    return text
