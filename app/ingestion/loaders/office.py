import logfire


def _parse_docx(file_path: str) -> str:
    from docx import Document

    doc = Document(file_path)
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts)


def _parse_pptx(file_path: str) -> str:
    from pptx import Presentation

    prs = Presentation(file_path)
    slides = []
    for slide in prs.slides:
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    texts.append(text)
            if getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        texts.append(" | ".join(cells))
        if texts:
            slides.append("\n".join(texts))
    return "\n\n".join(slides)


def parse_office(file_path: str):
    """
    Parse .docx and .pptx files with python-docx / python-pptx.
    unstructured was removed: on Windows its python-magic dependency loads
    Git's msys-magic-1.dll and hangs forever on import.
    """
    with logfire.span("office document parsing ", file_name=file_path):
        try:
            ext = file_path.lower().rsplit(".", 1)[-1]
            if ext == "docx":
                full_text = _parse_docx(file_path)
            elif ext == "pptx":
                full_text = _parse_pptx(file_path)
            else:
                raise ValueError(f"Unsupported office file type: {ext}")

            if not full_text.strip():
                logfire.warning(f"Office parser returned empty text for {file_path}")
            else:
                logfire.info(f"Sucessfully Parsed {len(full_text)} charachter")

            return full_text

        except Exception as e:
            logfire.error(f"office parse failed{e}")
            raise e
