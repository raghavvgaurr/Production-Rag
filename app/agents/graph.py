from langgraph.graph import StateGraph,END
from langgraph.checkpoint.memory import MemorySaver
from app.agents.state import AgentState
from app.agents.nodes.planner import Planner_node
from app.agents.nodes.responder import genrate_node
from app.agents.nodes.retrival import retrieve_node


workflow=StateGraph(AgentState)


workflow.add_node('planner',Planner_node)
workflow.add_node('retriever',retrieve_node)
workflow.add_node('responder',genrate_node)


def route_planner(state:AgentState):
    '''
    Route  the workflow  based on the planner decision
    '''

    if state['current_query']=='CONVERSATIONAL':
        return 'responder'
    return 'retriever'

workflow.set_entry_point('planner')

#Conditional Edge:Planner-> ROuter  -> (Retriever or Responder )
workflow.add_conditional_edges(
    "planner",
    route_planner,
    {
        'retriever':"retriever",
        'responder':'responder'
    }
)

workflow.add_edge('retriever','responder')
workflow.add_edge('responder',END)


checkpointer=MemorySaver()

rag_agent= workflow.compile(checkpointer=checkpointer)