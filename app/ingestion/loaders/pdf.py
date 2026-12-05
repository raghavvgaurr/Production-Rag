import logfire 
from pypdf import PdfReader

def parse_pdf(file_path:str)->str:
    '''Extract  text from PDF locally using PyPDF.
     Falls back to PDF plumber pages that yield no text. Example: image-heavy pages  '''
    with logfire.span("PDF Pasing (local)",file_name=file_path):
        try:
            reader=PdfReader(file_path)
            total_pages=len(reader.pages)
            logfire.info(f"PDF has {total_pages} pages")

            text_parts:list[str]=[]
            blank_page:list[int]=[]

            for i, page in enumerate(reader.pages):
                text=page.extract_text() or ''
                if text .strip():
                    text_parts.append(text)
                else:
                    blank_page.append(i + 1)

            # fall back :use pdfplumber for any  pages pypdf returned blank 
            if blank_page:
                logfire .info(f'PyPDF returns a blank page on {blank_page}- retrying with pdf plumber ')
                try:
                    import pdfplumber
                    with pdfplumber.open(file_path) as pdf:
                        for page_num in blank_page:
                            pdf_page=pdf.pages[page_num - 1]
                            fallback_text=pdf_page.extract_text() or ''
                            if fallback_text.strip():
                                text_parts.append(fallback_text)
                except Exception as plumber_err:
                    logfire.warning(f"pdf plumber fallback  failed : {plumber_err} ")

            full_text='\n'.join(text_parts)
            if not full_text.strip():
                logfire.warning(f"No text extracted from {file_path}; the file may be image-based")
            else:
                logfire.info(f"Extracted {len(full_text)} characters from {file_path}")
            return full_text
        except Exception as e:
            logfire.error(f"PDF parse Failed  for {file_path}:{e}")
            raise
            
