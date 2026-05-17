#!/usr/bin/env python3
"""
course-intake.py - Automated course intake and content structuring pipeline.

Processes raw course materials into structured JSON for course-distillation skill.
Reorganizes files, transcribes audio/video with Whisper, extracts text from documents.

Requirements (pip install):
    openai-whisper pdfplumber python-docx python-pptx openpyxl Pillow beautifulsoup4

Usage:
    python3 course-intake.py /path/to/course/folder
    python3 course-intake.py /path/to/folder --course-name "Course Name" --course-slug course-slug
    python3 course-intake.py /path/to/folder --whisper-model medium.en

Outputs:
    - av/                     (organized video/audio files)
    - misc/                   (organized document files)
    - course-content.json     (structured metadata and content)
    - intake-log.md           (processing log)
"""

import argparse
import csv
import json
import mimetypes
import re
import shutil
import sys
import tempfile
import traceback
from datetime import datetime, date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from html.parser import HTMLParser

# ─── Optional Imports ─────────────────────────────────────────────────────────

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from pptx import Presentation
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

try:
    from PIL import Image, ExifTags
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


# ─── Constants ────────────────────────────────────────────────────────────────

VIDEO_EXTENSIONS = {'.mp4', '.mov', '.webm', '.mkv', '.avi', '.m4v', '.flv', '.wmv'}
AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.wma', '.alac'}
AV_EXTENSIONS = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS

PDF_EXTENSIONS = {'.pdf'}
WORD_EXTENSIONS = {'.docx', '.doc'}
PPTX_EXTENSIONS = {'.pptx', '.ppt'}
EXCEL_EXTENSIONS = {'.xlsx', '.xls', '.xlsm'}
CSV_EXTENSIONS = {'.csv'}
HTML_EXTENSIONS = {'.html', '.htm'}
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.heic'}
TEXT_EXTENSIONS = {'.txt', '.md', '.rst', '.json', '.yaml', '.yml', '.log'}


# ─── HTML Parser ──────────────────────────────────────────────────────────────

class MLStripper(HTMLParser):
    """Strip HTML tags and extract text."""
    def __init__(self):
        super().__init__()
        self.reset()
        self.fed = []
        self.convert_charrefs = True

    def handle_data(self, d):
        self.fed.append(d)

    def handle_starttag(self, tag, attrs):
        if tag in ('p', 'br', 'div', 'li', 'td', 'tr'):
            self.fed.append('\n')

    def handle_endtag(self, tag):
        if tag in ('p', 'div', 'table', 'blockquote'):
            self.fed.append('\n')

    def get_data(self):
        return ''.join(self.fed)


def strip_html_tags(html: str) -> str:
    """Strip HTML tags and return plain text."""
    try:
        s = MLStripper()
        s.feed(html)
        text = s.get_data()
    except Exception:
        text = re.sub(r'<[^>]+>', ' ', html)

    # Clean whitespace
    text = re.sub(r'\n\s*\n', '\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip()


# ─── Utility Functions ────────────────────────────────────────────────────────

def slugify(name: str) -> str:
    """Convert filename to URL-friendly slug."""
    name = Path(name).stem.lower()
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'[\s_]+', '-', name)
    name = re.sub(r'-+', '-', name)
    return name.strip('-')


def derive_course_info(folder_path: Path, args) -> Tuple[str, str]:
    """Derive course name and slug from folder or arguments."""
    slug = args.course_slug if args.course_slug else slugify(folder_path.name)
    name = args.course_name if args.course_name else ' '.join(w.capitalize() for w in slug.split('-'))
    return slug, name


def count_words(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def safe_read_text(file_path: Path, encodings=None) -> str:
    """Read text file with fallback encodings."""
    if encodings is None:
        encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'iso-8859-1']

    for encoding in encodings:
        try:
            return file_path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue

    # Last resort
    return file_path.read_text(encoding='utf-8', errors='replace')


# ─── Extraction Functions ─────────────────────────────────────────────────────

def extract_pdf_text(file_path: Path) -> Tuple[str, Optional[int]]:
    """Extract text from PDF. Returns (text, page_count)."""
    if not PDFPLUMBER_AVAILABLE:
        raise ImportError('pdfplumber not installed: pip install pdfplumber')

    text_parts = []
    page_count = 0

    with pdfplumber.open(file_path) as pdf:
        page_count = len(pdf.pages)
        for i, page in enumerate(pdf.pages, 1):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(f'--- Page {i} ---\n{page_text}')

    return '\n\n'.join(text_parts), page_count


def extract_docx_text(file_path: Path) -> Tuple[str, Optional[int]]:
    """Extract text from DOCX. Returns (text, paragraph_count)."""
    if not DOCX_AVAILABLE:
        raise ImportError('python-docx not installed: pip install python-docx')

    doc = Document(file_path)
    text_parts = [p.text for p in doc.paragraphs if p.text.strip()]

    # Include table content
    for table in doc.tables:
        for row in table.rows:
            row_text = ' | '.join(cell.text.strip() for cell in row.cells)
            if row_text.strip():
                text_parts.append(row_text)

    return '\n'.join(text_parts), len(doc.paragraphs)


def extract_pptx_text(file_path: Path) -> Tuple[str, Optional[int]]:
    """Extract text from PPTX. Returns (text, slide_count)."""
    if not PPTX_AVAILABLE:
        raise ImportError('python-pptx not installed: pip install python-pptx')

    prs = Presentation(file_path)
    text_parts = []

    for i, slide in enumerate(prs.slides, 1):
        slide_texts = []
        for shape in slide.shapes:
            if hasattr(shape, 'text') and shape.text.strip():
                slide_texts.append(shape.text.strip())
        if slide_texts:
            text_parts.append(f'--- Slide {i} ---\n' + '\n'.join(slide_texts))

    return '\n\n'.join(text_parts), len(prs.slides)


def extract_xlsx_text(file_path: Path) -> Tuple[str, Optional[int]]:
    """Extract text from Excel. Returns (text, sheet_count)."""
    if not OPENPYXL_AVAILABLE:
        raise ImportError('openpyxl not installed: pip install openpyxl')

    wb = openpyxl.load_workbook(file_path, data_only=True)
    text_parts = []

    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        sheet_text = [f'--- Sheet: {sheet_name} ---']

        for row in sheet.iter_rows(values_only=True):
            row_vals = [str(v) if v is not None else '' for v in row]
            if any(row_vals):
                sheet_text.append(' | '.join(row_vals))

        text_parts.append('\n'.join(sheet_text))

    return '\n\n'.join(text_parts), len(wb.sheetnames)


def extract_csv_text(file_path: Path) -> Tuple[str, None]:
    """Extract text from CSV. Returns (text, None)."""
    content = safe_read_text(file_path)
    reader = csv.reader(content.splitlines())
    rows = [' | '.join(row) for row in reader]
    return '\n'.join(rows), None


def extract_html_text(file_path: Path) -> Tuple[str, None]:
    """Extract text from HTML. Returns (text, None)."""
    content = safe_read_text(file_path)

    if BS4_AVAILABLE:
        soup = BeautifulSoup(content, 'html.parser')
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        text = soup.get_text(separator='\n', strip=True)
    else:
        text = strip_html_tags(content)

    # Clean whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return '\n'.join(lines), None


def extract_image_metadata(file_path: Path) -> Tuple[str, None]:
    """Extract image metadata. Returns (description, None)."""
    parts = [f'[Image: {file_path.name}]']
    parts.append('Visual content — review manually for diagrams, screenshots, charts.')

    if not PIL_AVAILABLE:
        return '\n'.join(parts), None

    try:
        with Image.open(file_path) as img:
            parts.append(f'Format: {img.format}, Size: {img.width}x{img.height}')

            # EXIF data
            try:
                exif = img._getexif()
                if exif:
                    parts.append('EXIF:')
                    for tag_id, value in list(exif.items())[:5]:  # Limit to first 5
                        tag = ExifTags.TAGS.get(tag_id, tag_id)
                        if not isinstance(value, bytes):
                            parts.append(f'  {tag}: {value}')
            except Exception:
                pass
    except Exception:
        pass

    return '\n'.join(parts), None


def extract_text_file(file_path: Path) -> Tuple[str, None]:
    """Read text file directly. Returns (text, None)."""
    return safe_read_text(file_path), None


def extract_misc_content(file_path: Path) -> Tuple[str, Dict[str, Any]]:
    """Extract content from misc file. Returns (text, metadata)."""
    ext = file_path.suffix.lower()
    metadata = {}

    try:
        if ext in PDF_EXTENSIONS:
            text, pages = extract_pdf_text(file_path)
            metadata['pages'] = pages
        elif ext in WORD_EXTENSIONS:
            text, para_count = extract_docx_text(file_path)
            metadata['paragraphs'] = para_count
        elif ext in PPTX_EXTENSIONS:
            text, slides = extract_pptx_text(file_path)
            metadata['slides'] = slides
        elif ext in EXCEL_EXTENSIONS:
            text, sheets = extract_xlsx_text(file_path)
            metadata['sheets'] = sheets
        elif ext in CSV_EXTENSIONS:
            text, _ = extract_csv_text(file_path)
        elif ext in HTML_EXTENSIONS:
            text, _ = extract_html_text(file_path)
        elif ext in IMAGE_EXTENSIONS:
            text, _ = extract_image_metadata(file_path)
        elif ext in TEXT_EXTENSIONS:
            text, _ = extract_text_file(file_path)
        else:
            # Try to read as text
            text, _ = extract_text_file(file_path)

    except ImportError as e:
        text = f'[Extraction skipped: {str(e)}]'
    except Exception as e:
        text = f'[Error extracting content: {str(e)}]'

    return text, metadata


def transcribe_av_file(file_path: Path, model_name: str) -> Tuple[str, Optional[float]]:
    """Transcribe audio/video with Whisper. Returns (transcript, duration)."""
    if not WHISPER_AVAILABLE:
        raise ImportError('openai-whisper not installed: pip install openai-whisper')

    model = whisper.load_model(model_name)
    result = model.transcribe(str(file_path), language='en', verbose=False)

    # Clean transcript
    text = result.get('text', '').strip()
    text = re.sub(r'\[Music\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\[Applause\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\[Laughter\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'  +', ' ', text)

    duration = result.get('duration')
    return text, duration


# ─── Main Processing ─────────────────────────────────────────────────────────

def process_course_folder(
    course_folder: Path,
    course_name: str,
    course_slug: str,
    whisper_model: str,
    delete_originals: bool = False
) -> Dict[str, Any]:
    """Process entire course folder. Returns course data structure."""

    intake_date = date.today().isoformat()
    processed_time = datetime.now()

    # Setup directories
    av_dir = course_folder / 'av'
    misc_dir = course_folder / 'misc'
    av_dir.mkdir(exist_ok=True)
    misc_dir.mkdir(exist_ok=True)

    # Collect files (exclude already organized and output files)
    all_files = []
    for file_path in course_folder.rglob('*'):
        if not file_path.is_file():
            continue

        # Skip files in organized subfolders
        try:
            rel = file_path.relative_to(course_folder)
            if rel.parts[0] in ('av', 'misc'):
                continue
        except ValueError:
            pass

        # Skip output files
        if file_path.name in ('course-content.json', 'intake-log.md'):
            continue

        all_files.append(file_path)

    # Categorize files
    av_files = sorted([f for f in all_files if f.suffix.lower() in AV_EXTENSIONS])
    misc_files = sorted([f for f in all_files if f not in av_files])

    # Initialize tracking
    sources = []
    failed = []
    log_lines = []
    total_words = 0

    def log_msg(status: str, filename: str, details: str = ''):
        msg = f'[{datetime.now().strftime("%H:%M:%S")}] {status}: {filename}'
        if details:
            msg += f' ({details})'
        log_lines.append(msg)
        print(msg)

    print(f'\n{"="*60}')
    print(f'Processing {len(av_files)} AV file(s) — Whisper model: {whisper_model}')
    print(f'{"="*60}\n')

    # Process AV files
    for i, av_file in enumerate(av_files, 1):
        print(f'[{i}/{len(av_files)}] Transcribing: {av_file.name}')

        # Move to av/ folder
        dest_path = av_dir / av_file.name
        counter = 1
        while dest_path.exists():
            dest_path = av_dir / f'{av_file.stem}_{counter}{av_file.suffix}'
            counter += 1
        shutil.move(str(av_file), str(dest_path))

        # Transcribe
        source_id = f'{i:03d}-{slugify(dest_path.name)}'
        processed_at = processed_time.isoformat()

        try:
            transcript, duration = transcribe_av_file(dest_path, whisper_model)
            word_count = count_words(transcript)

            # Delete original only if explicitly requested
            deleted = False
            if delete_originals:
                dest_path.unlink()
                deleted = True
                log_msg('DELETED', dest_path.name, 'original removed after transcription')

            source = {
                'id': source_id,
                'original_filename': av_file.name,
                'source_type': 'video' if av_file.suffix.lower() in VIDEO_EXTENSIONS else 'audio',
                'category': 'av',
                'duration_seconds': duration,
                'content': transcript,
                'word_count': word_count,
                'processed_at': processed_at,
                'deleted_original': deleted
            }
            sources.append(source)
            total_words += word_count

            detail = f'{word_count} words'
            if duration:
                detail += f', {duration/60:.1f} min'
            log_msg('TRANSCRIBED', av_file.name, detail)

        except Exception as e:
            failed.append({
                'filename': av_file.name,
                'error': f'Transcription failed: {str(e)}',
                'deleted_original': False
            })
            log_msg('FAILED', av_file.name, str(e)[:100])

    # Process misc files
    print(f'\n{"="*60}')
    print(f'Processing {len(misc_files)} misc file(s)')
    print(f'{"="*60}\n')

    base_num = len(av_files)
    for i, misc_file in enumerate(misc_files, 1):
        print(f'[{i}/{len(misc_files)}] Extracting: {misc_file.name}')

        # Move to misc/ folder
        dest_path = misc_dir / misc_file.name
        counter = 1
        while dest_path.exists():
            dest_path = misc_dir / f'{misc_file.stem}_{counter}{misc_file.suffix}'
            counter += 1
        shutil.move(str(misc_file), str(dest_path))

        # Extract content
        source_id = f'{base_num + i:03d}-{slugify(dest_path.name)}'
        processed_at = processed_time.isoformat()

        try:
            content, ext_metadata = extract_misc_content(dest_path)
            word_count = count_words(content)

            # Delete original only if explicitly requested
            deleted = False
            if delete_originals:
                dest_path.unlink()
                deleted = True
                log_msg('DELETED', dest_path.name, 'original removed after extraction')

            source_type = dest_path.suffix.lower().lstrip('.')
            source = {
                'id': source_id,
                'original_filename': misc_file.name,
                'source_type': source_type,
                'category': 'misc',
                'content': content,
                'word_count': word_count,
                'processed_at': processed_at,
                'deleted_original': deleted
            }

            # Add metadata fields if present
            if ext_metadata:
                source.update(ext_metadata)

            sources.append(source)
            total_words += word_count

            detail = f'{word_count} words'
            for k, v in ext_metadata.items():
                if v is not None:
                    detail += f', {k}={v}'
            log_msg('EXTRACTED', misc_file.name, detail)

        except Exception as e:
            failed.append({
                'filename': misc_file.name,
                'error': f'Extraction failed: {str(e)}',
                'deleted_original': False
            })
            log_msg('FAILED', misc_file.name, str(e)[:100])

    # Remove empty subdirectories (excluding av/ and misc/)
    for dirpath in sorted(course_folder.rglob('*'), reverse=True):
        if dirpath.is_dir() and dirpath not in (av_dir, misc_dir):
            try:
                dirpath.rmdir()  # only succeeds if empty
                log_msg('REMOVED', dirpath.name, 'empty folder deleted')
            except OSError:
                pass  # not empty, leave it

    # Build JSON structure
    course_data = {
        'course_slug': course_slug,
        'course_name': course_name,
        'intake_date': intake_date,
        'source_dir': str(course_folder.resolve()),
        'whisper_model': whisper_model,
        'total_sources': len(sources),
        'total_words': total_words,
        'av_count': len(av_files),
        'misc_count': len(misc_files),
        'sources': sources,
        'failed': failed,
        'intake_log': f'intake-log.md'
    }

    return course_data, log_lines


def main():
    parser = argparse.ArgumentParser(
        description='Process raw course materials into structured JSON for course-distillation.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python3 course-intake.py /path/to/folder
  python3 course-intake.py ./my-course --course-name "Breakthrough Advertising" --course-slug breakthrough-ads
  python3 course-intake.py ./my-course --whisper-model medium.en
        '''
    )

    parser.add_argument('folder', type=Path, help='Course folder path')
    parser.add_argument('--course-name', help='Course display name (auto-detected if omitted)')
    parser.add_argument('--course-slug', help='Course slug (auto-detected if omitted)')
    parser.add_argument('--whisper-model', default='base.en',
                       help='Whisper model: tiny.en, base.en, small.en, medium.en, large (default: base.en)')
    parser.add_argument('--delete-originals', action='store_true', default=False,
                       help='Delete original files after successful transcription/extraction (default: keep originals)')

    args = parser.parse_args()

    # Validate folder
    course_folder = args.folder.resolve()
    if not course_folder.exists():
        print(f'Error: Folder not found: {course_folder}', file=sys.stderr)
        sys.exit(1)

    # Derive course info
    course_slug, course_name = derive_course_info(course_folder, args)

    print(f'\n{"="*60}')
    print(f'Course Intake Pipeline')
    print(f'Folder: {course_folder.name}')
    print(f'Name:   {course_name}')
    print(f'Slug:   {course_slug}')
    print(f'{"="*60}')

    # Process course
    try:
        course_data, log_lines = process_course_folder(
            course_folder,
            course_name,
            course_slug,
            args.whisper_model,
            delete_originals=args.delete_originals
        )
    except Exception as e:
        print(f'\nFatal error: {str(e)}', file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

    # Write outputs
    json_path = course_folder / 'course-content.json'
    log_path = course_folder / 'intake-log.md'

    # Write JSON
    with open(json_path, 'w') as f:
        json.dump(course_data, f, indent=2)
    print(f'\n✓ JSON saved: {json_path.name}')

    # Write log
    with open(log_path, 'w') as f:
        f.write(f'# Course Intake Log\n\n')
        f.write(f'**Course:** {course_name}\n')
        f.write(f'**Slug:** {course_slug}\n')
        f.write(f'**Date:** {date.today().isoformat()}\n')
        f.write(f'**Folder:** {course_folder}\n\n')
        f.write(f'## Processing Log\n\n')
        f.write('\n'.join(log_lines))
        f.write(f'\n\n## Summary\n\n')
        f.write(f'- Total sources: {course_data["total_sources"]}\n')
        f.write(f'- AV files: {course_data["av_count"]}\n')
        f.write(f'- Misc files: {course_data["misc_count"]}\n')
        f.write(f'- Total words: {course_data["total_words"]}\n')
        f.write(f'- Failed: {len(course_data["failed"])}\n')
    print(f'✓ Log saved: {log_path.name}')

    print(f'\n{"="*60}')
    print(f'Intake Complete')
    print(f'  Sources:  {course_data["total_sources"]}')
    print(f'  Words:    {course_data["total_words"]}')
    print(f'  Failed:   {len(course_data["failed"])}')
    print(f'  Output:   {json_path.name}')
    print(f'{"="*60}\n')


if __name__ == '__main__':
    main()
