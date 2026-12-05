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
            for element in soup.find_all(["script", "style", "meta", "noscript"]):
                element.decompose()

            #2 Extract Text 
            text=soup.get_text(separator='\n')

            #3 clean whitespace (collapse   muliple newlines)
            lines=(line.strip() for line in text.splitlines())
            text_clean='\n'.join(line for line in lines if line)
            return text_clean

        except Exception as e:
            logfire.error(f"HTML Parse Failed :{e}")
            raise e
