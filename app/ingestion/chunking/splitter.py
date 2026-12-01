from typing import Listist
import logfire



def chunk_text(text:str, chunk_size :int=1500)->List[str]:
    """Simple semantic chunker that splits by paragraphs,
    Ensure  chunks do not exceed the specified size.
    """

    with logfire.span('Text chuncking',text_length=len(text)):
        if not text.strip():
            return []

        paragraph=text.split('\n\n')
        chunks=[]
        current_chunk=''

        for p in paragraph:
            if len(current_chunk)+len(p)<chunk_size:
                current_chunk+=p + '\n\n'
            else:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                current_chunk=p + '\n\n'
        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        vaild_chunks=[c for c in chunks if c.strip()]
        logfire.info(f"GEnreated {len(vaild_chunks)} chunks")
        return vaild_chunks
    