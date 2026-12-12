import logfire 
import time
from flashrank import Ranker,RerankRequest

# lazy intializtion ranker is loaded on the first use  to ensure logfire.config
_ranker=None


def _get_ranker()-> Ranker:
    '''
    Intialize  the flashRank  engine  lazily 
    FlashRank  uses a local ONNX model (ms-macro-MiniLM-L-6-v2) for  ultra- fast reranker'''

    global _ranker
    if _ranker is None:
        logfire.info(" Initializing  FlashRank Model (TinyBERT) locally ...")
        try:
            # we use a specific  cache directory avoid  permission  issues  in production 
            _ranker=Ranker(cache_dir='/tmp/flashrank')
        except Exception:
            _ranker=Ranker()

    return _ranker


def rerank_documents(query:str,documents:list[str],top_n:int=5)-> list[str]:
    '''
    Refine  retrival  results  by re scoring  documents against the query  semantically
    
    why FlashRank?
    Standard  vector search (Cosine Similarity)  is fast  but  mathematically  "fuzzy.
    FlashRank  uses  a Cross-Encoder  approach  which is  much more  precise  but usually 
    FlashRanker solves  this by  using  highly  optimized ,quantized  ONNX  models locally
    "'''

    if not documents:
        return[]
    start_time=time.time()
    logfire.info(f"[Reranker] Sending {len(documents)} docs  to flashranker Cross -Encoder")

    try:
        ranker=_get_ranker()

        passages=[
            {'id':i,"text":doc}
            for i ,doc in enumerate(documents)
        ]

        request=RerankRequest(query=query,passages=passages)
        results=ranker.rerank(request)


        reranked_docs=[]
        for res in results[:top_n]:
            reranked_docs.append(res['text'])

        duration=time.time()-start_time
        top_score=results[0]['score'] if results else 'N/A'
        logfire.info(f'[Reranker] Done  in  {duration:.2f}s Top Semantic  Score: {top_score}')

        return reranked_docs

    except Exception as e:
        logfire.error(f"[Reranker] SEmantic Reranking failed {e} ")

        return documents