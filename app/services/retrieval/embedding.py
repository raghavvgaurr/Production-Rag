import re
import time
import  logfire
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.config import Settings

BATCH_SIZE=20  # smaller batches stay under the free-tier tokens-per-minute limit
_GEMINI_DIM=3072
_FALLBACK_DIM=768


_active_model=None
_mode_type:str|None=None # gemini  or fall back 

def _probe_gemini():
    '''
    Try  on embed  call to verify  Gemini is reachable.Returns models or None
    '''
    try:
        model=GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-2-preview",
            google_api_key=Settings.GEMINI_API_KEY
        )
        model.embed_query('probe')
        logfire.info("Gemini embeddings  ready (gemini-embedding-2-preview,3072-dim).")
        return model
    except Exception as e:
        logfire.warning(f"Gemini probe failed : {e} will use senteeeence transformer  Fallback")
        return None
def _load_fallback():
    from sentence_transformers import SentenceTransformer
    logfire.info("Loading sentence transformer. fall back (all-mpnet-base-v2,768-dim)")
    return SentenceTransformer("all-mpnet-base-v2")

def _init():
    global _active_model,_mode_type
    if _active_model  is not None:
        return
    gemini=_probe_gemini()
    if gemini:
        _active_model=gemini
        _mode_type='gemini'
    else:
        _active_model=_load_fallback()
        _mode_type='fallback'


def get_embedding_dim()->int:
    ''''Return  the vector  dimension  for the activate  model . Call  after _init()'''
    _init()
    return _GEMINI_DIM if _mode_type=='gemini' else _FALLBACK_DIM


_MAX_ATTEMPTS=6


def _retry_wait(err:str, attempt:int)->float:
    '''Use the retryDelay Gemini sends back (e.g. 'retryDelay': '17s'); otherwise back off 15s, 30s, 45s...'''
    m=re.search(r"retrydelay'?\"?\s*:\s*'?\"?(\d+(?:\.\d+)?)s", err)
    if m:
        return float(m.group(1)) + 2
    return 15 * (attempt + 1)


def _embed_batch(batch:list[str])->list[list[float]]:
    if _mode_type=='gemini':
        for  atttempt in range(_MAX_ATTEMPTS):
            try:
                return _active_model.embed_documents(batch)
            except Exception as e:
                err=str(e).lower()
                is_rate_limit=any(x in err  for x in ("429",'rate limit','quota' ,'resource_exhausted'))
                if is_rate_limit and 'perday' in err.replace('_','').replace(' ',''):
                    logfire.error("Gemini DAILY quota is used up - try again tomorrow or use another API key")
                    raise
                if is_rate_limit and atttempt < _MAX_ATTEMPTS-1:
                    wait=_retry_wait(err, atttempt)
                    logfire.warning(
                        f"Gemini rate limit -retrying  in {wait:.0f}s"
                        f"(attempt {atttempt+1}/{_MAX_ATTEMPTS})"
                    )
                    time.sleep(wait)
                else:
                    logfire.error(f"Gemini embedding Failed : {e}")
                    raise
        raise RuntimeError(f"Gemini rate Limit persisted after {_MAX_ATTEMPTS} attempts .")
    else:
            return _active_model.encode(batch, show_progress_bar=False).tolist()
     

def embed_query(query:str)->list[float]:
    _init()
    if _mode_type=='gemini':
        return _active_model.embed_query(query)
    
    return _active_model.encode([query], show_progress_bar=False)[0].tolist()


def embed_texts(texts:list[str])->list[list[float]]:
    _init()
    all_embedding:list [list[float]]=[]
    for i in range(0,len(texts),BATCH_SIZE):
        batch=texts[i:i+BATCH_SIZE]
        with logfire.span("Embed batches",model=_mode_type,start=i,size=len(batch)):
            all_embedding.extend(_embed_batch(batch))

    return all_embedding


