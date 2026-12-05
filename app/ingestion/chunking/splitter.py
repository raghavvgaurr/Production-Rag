from typing import List
import logfire



def chunk_text(text:str, chunk_size :int=1500)->List[str]:
    """Simple semantic chunker that splits by paragraphs,
    Ensure  chunks do not exceed the specified size.
    """

    with logfire.span('Text chuncking',text_length=len(text)):
        if not text.strip():
            return []

        paragraph=[]
        for block in text.split('\n\n'):
            if len(block)<chunk_size:
                paragraph.append(block)
                continue
            # block too big (e.g. HTML text joined by single newlines): split it by lines,
            # and hard-cut any single line that is still longer than chunk_size
            piece=''
            for line in block.split('\n'):
                while len(line)>=chunk_size:
                    if piece.strip():
                        paragraph.append(piece.strip())
                        piece=''
                    paragraph.append(line[:chunk_size-1])
                    line=line[chunk_size-1:]
                if len(piece)+len(line)+1>=chunk_size:
                    paragraph.append(piece.strip())
                    piece=''
                piece+=line+'\n'
            if piece.strip():
                paragraph.append(piece.strip())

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
    