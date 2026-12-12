from app.agents.state import AgentState
from app.config import Settings
from langchain_groq import ChatGroq
import logfire


# Direct Groq Call - the LLm Gateway(portkey routing/fallback/caching)
llm=ChatGroq(api_key=Settings.GROQ_API_KEY,model=Settings.GROQ_MODEL)

def genrate_node(state:AgentState):
    '''
    Syntesizes a response  using both 
    Documntation Context  and  Conversational History'''

    query=state['current_query']
    history_str=''
    for msg  in state['messages'][:-1]:
        role='User' if msg ['role']=='user' else 'Assistant'
        history_str+=f'{role}:{msg['content']}\n'

    user_msg=state['messages'][-1]['content'] if state['messages'] else ''

    if query=='CONVERSATIONAL':
        logfire.info('Genrating  conversational  response  using memory.')
        prompt=f'''
        Youa are a friendly  and helpful  Entreprise AI Assisatnt .
        Answer  the user  latest  message using  the  COVERSATION HISTORY  below.
        
        CONVERSATION HiSTORY:
        {history_str}
        
        LATEST MESSAGE:
        "{user_msg}"
        '''
    else:
        logfire.info("Genrating Technical Rag Response.")
        max_context_chars=25000
        full_context=''

        for doc in state['documents']:
            if len(full_context)+len(doc)<max_context_chars:
                full_context+=doc + '\n\n'
            else:
                logfire.warning("context truncated  to fit  Groq  TPM limits. ")
                break
        prompt=f'''
        Youa are the  a Senior  Technical  Architect.
        Answer  the question  using  the  TECHNICAl  CONTEXT  provided .
        
        TECHNICAL CONTEXT :
        {full_context}
        
        CONVERSATIONAL HISTORY:
        {history_str}
        
        USER QUESTION :
        "{user_msg}"'''

    # Both branches (conversational and technical) share the same LLM call
    with logfire.span(" LLM Synthesis"):
        try:
            content=llm.invoke(prompt).content
            logfire.info("Response  synthesised  via LLM ")

            return{
                'final_answer':content,
                'status':"REsponse  genrated .",
                'plan':state['plan'],
                'messages':[{'role':'assistant','content':content}]
            }
        except Exception as e:
            logfire.error(f'LLM Genration Failed : {e}')
            # Return a state update instead of None, otherwise LangGraph crashes
            return{
                'final_answer':"Sorry, I could not generate an answer right now. Please try again.",
                'status':'error',
                'plan':state['plan']+['LLM call failed'],
            }