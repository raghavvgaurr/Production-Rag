from app.agents.state import AgentState
from app.config import Settings
from langchain_groq import ChatGroq
import logfire


# Direct Groq Call - the LLm Gateway(portkey routing/fallback/caching)
llm=ChatGroq(api_key=Settings.GROQ_API_KEY,model=Settings.GROQ_MODEL)

def Planner_node(state:AgentState):
    '''The planner decides whether the search  is needed  based on  the ENTIRE CPONVERSATION '''

    # Get Conversation History(excluding the  latest message)
    history=''
    for msg in  state['messages'][:-1]:
        role='User' if msg['role']=='user' else 'Assistant'
        history+=f'{role}:{msg['content']}\n'

    user_message=state['messages'][-1]['content'] if state['messages']==True else None

    prompt=f'''
    You are  aaan intelligent  Assistant Planner .
    Analyze  the conversation  history  and the  latest  user  messages
    
    CONVERSATION HISTORY:
    {history}
    
    LATEST MESSAGE"
    {user_message}
    
    Task:
    1. If the  latest Message is greeting  (hi,hello) or a question that can be answered  using  ONLY the conversation  history  above (e.g "what is  my name ), response 
    2. If it  is  a technical question  about Kubernetes,Intel, or 
    Networking  that requires  fresh  documentation,
    output  a refined  search query. 
    
    Output ONLY 'COVERSATIONAL' or the search query.'''

    with logfire.span(" Planner  Decision"):
        decision=llm.invoke(prompt).content.strip()
        logfire.info(f'Intent  identified :' {decision})

    if decision=='CONVERSATIONAL':
        return{
            'current_query':'CONVERSATIONAL',
            'status':'handling coversationally (using memmory)...',
            'plan':['Intent : Conversational/Memory','Retrival:Skipped']
        }
    return{
        'current_query':decision,
        'status':f'Technical  resarch needed.  Searching  for: {decision}',
        'plan':['Intent: Technical',f'Search Term : {decision}']
    }
    