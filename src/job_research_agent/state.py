from typing import Any, Dict, List, TypedDict


class AgentState(TypedDict, total=False):
    question: str
    output_name: str
    planned_queries: List[str]
    search_results: List[Dict[str, Any]]
    raw_search_batches: List[Dict[str, Any]]
    search_summary: str
    answer: str
    debug_log: List[str]
    report_path: str
    debug_path: str
