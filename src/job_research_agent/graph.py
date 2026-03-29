from functools import partial

from langgraph.graph import END, START, StateGraph

from .config import get_settings
from .nodes import (
    AgentDependencies,
    generate_answer,
    plan_searches,
    save_outputs,
    search_web,
    summarize_results,
)
from .state import AgentState



def build_graph():
    settings = get_settings()
    deps = AgentDependencies(settings)

    workflow = StateGraph(AgentState)
    workflow.add_node("plan_searches", partial(plan_searches, deps=deps))
    workflow.add_node("search_web", partial(search_web, deps=deps))
    workflow.add_node("summarize_results", partial(summarize_results, deps=deps))
    workflow.add_node("generate_answer", partial(generate_answer, deps=deps))
    workflow.add_node("save_outputs", partial(save_outputs, deps=deps))

    workflow.add_edge(START, "plan_searches")
    workflow.add_edge("plan_searches", "search_web")
    workflow.add_edge("search_web", "summarize_results")
    workflow.add_edge("summarize_results", "generate_answer")
    workflow.add_edge("generate_answer", "save_outputs")
    workflow.add_edge("save_outputs", END)

    return workflow.compile()
