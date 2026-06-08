"""
SmartHire - CV Text Extractor
Reads text from uploaded PDF or TXT files
"""
import os
import PyPDF2


def extract_text_from_file(filepath):
    """
    Extract plain text from a PDF or TXT file.
    Returns the text as a string.
    """
    _, ext = os.path.splitext(filepath)
    ext = ext.lower()

    if ext == '.pdf':
        return _read_pdf(filepath)
    elif ext in ['.txt', '.text']:
        return _read_txt(filepath)
    else:
        raise ValueError(f'Unsupported file type: {ext}. Please upload PDF or TXT.')


def _read_pdf(filepath):
    text = ''
    try:
        with open(filepath, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += (page.extract_text() or '') + '\n'
    except Exception as e:
        raise RuntimeError(f'Could not read PDF: {e}')
    return text.strip()


def _read_txt(filepath):
    for encoding in ['utf-8', 'latin-1', 'cp1252']:
        try:
            with open(filepath, 'r', encoding=encoding) as f:
                return f.read().strip()
        except UnicodeDecodeError:
            continue
    raise RuntimeError('Could not decode text file. Please save it as UTF-8.')
