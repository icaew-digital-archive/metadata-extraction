"""
Original file names as context for the model.

File names sometimes carry information the document itself doesn't (a date, a
reference number, an event), so the model is told each file's original name and
asked to use it where it helps, with the document's content taking precedence.

Where the original name comes from:
  1. original_filenames.jsonl, written by download_preservica_assets.py next to
     the downloaded files (one JSON object per line, appended as each asset is
     downloaded, so it survives an interrupted download). Needed when files are
     saved under their Preservica asset reference, which says nothing about the
     content.
  2. otherwise, the file's own name (with its original extension, if it was
     converted to PDF), unless that name is just a Preservica asset reference.
"""

import json
import os
import re
from typing import Dict, Optional

FILENAME_MAPPING_FILE = 'original_filenames.jsonl'

UUID_RE = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I)


def load_filename_mapping(folder: str) -> Dict[str, str]:
    """Read original_filenames.jsonl from a folder: {downloaded file stem: original filename}.

    Each line is {"stem": ..., "filename": ...}; for a stem listed twice, the first wins.
    """
    path = os.path.join(folder, FILENAME_MAPPING_FILE)
    mapping: Dict[str, str] = {}
    if not os.path.exists(path):
        return mapping
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue  # e.g. a line cut short by an interrupted download
                if entry.get('stem') and entry.get('filename'):
                    mapping.setdefault(entry['stem'], entry['filename'])
    except Exception as e:
        print(f"Warning: Could not read {FILENAME_MAPPING_FILE}: {e}")
    return mapping


def save_filename_mapping(folder: str, entries: Dict[str, str]) -> None:
    """Append entries ({stem: original filename}) to original_filenames.jsonl in a folder."""
    if not entries:
        return
    with open(os.path.join(folder, FILENAME_MAPPING_FILE), 'a', encoding='utf-8') as f:
        for stem, filename in entries.items():
            f.write(json.dumps({'stem': stem, 'filename': filename}, ensure_ascii=False) + '\n')


def original_filename(pdf_path: str, original_format: Optional[str] = None,
                      mapping: Optional[Dict[str, str]] = None) -> Optional[str]:
    """Return the original name of the file a PDF came from, or None if it isn't known."""
    folder, name = os.path.split(pdf_path)
    stem = os.path.splitext(name)[0]
    if mapping is None:
        mapping = load_filename_mapping(folder)
    if mapping.get(stem):
        return mapping[stem]
    if UUID_RE.match(stem):
        return None  # saved under its asset reference: the name says nothing
    ext = (original_format or 'pdf').lower().lstrip('.')
    return f"{stem}.{ext}"


def filename_source_note(filename: Optional[str], template: str) -> Optional[str]:
    """Fill the profile's file name note template, or None if there is no name to give."""
    if not filename or not template:
        return None
    return template.format(filename=filename)
