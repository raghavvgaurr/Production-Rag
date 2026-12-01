from bs4 import BeautifulSoup
import logfire

def parse_html(file_path:str):
    """
    Parse HTML content using Beautiful Soup. 
    Clean script style and extract beautiful content.
    """
    with logfire.span("HTML Parsing",filename=file_path):
        try:
            with open(file_path,'r',encoding='utf-8',errors='ignore')as f:
                content=f.read()
            soup=BeautifulSoup(content,"html.parser")

            #1 Remove Junk (Scripts,Style,Metadata)
            for scripts in soup[Tag](["scripts","style","meta","noscript"]):
                scripts.decompose()

            #2 Extract Text 
            text=soup.get_text(separator='\n')

            #3 clean whitespace (collapse   muliple newlines)
            lines=(lines.strip() for  line in  text.splitlines())
            chunks=(phrases.strip() for line in lines for phrases in line.split(" "))
            text_clean='\n'.join(chunk for chunk in chunks if chunk )
            return text_clean

        except Exception as e:
            logfire.error(f"HTML Parse Failed :{e}")
            raise e