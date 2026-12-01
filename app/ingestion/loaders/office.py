import logfire
from unstructured.partition.auto import partition

def parse_office(file_path:str):
    """
    Using unstructured library Parse. office docum,ents . docs and .pptx    
    Unlike PDF, these formats are structured and lightweight SO THEY ARE PROCESSED locally. """
    with logfire.span("office document parsing ",file_name=file_path):
        try:
            # unstructured automtically detects  if  its docs or pptx
            elements=partition(filename=file_path)
            full_text="\n".join([str(el) for el in elements])


            if not full_text.strip():
                logfire.warning(f"Unstructured: return empty text for {file_path}")
            else:
                logfire.info(f"Sucessfully Parsed {len(full_text)} charachter")

            return full_text
        
        except Exception as e:
            logfire.error(f"office parse failed{e}")
            raise e