from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from tavily import TavilyClient

from .config import Settings
from .state import AgentState


class AgentDependencies:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.tavily = TavilyClient(api_key=settings.tavily_api_key)
        self.llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.google_api_key,
            temperature=0.2,
        )


def _append_log(state: AgentState, message: str) -> List[str]:
    current = list(state.get("debug_log", []))
    current.append(message)
    return current


def _format_results(results: List[Dict[str, Any]]) -> str:
    blocks = []
    for index, item in enumerate(results, start=1):
        title = item.get("title", "Ukendt titel")
        url = item.get("url", "Ukendt URL")
        content = item.get("content", "Intet uddrag")
        score = item.get("score", "ukendt")
        blocks.append(
            f"[{index}]\n"
            f"Titel: {title}\n"
            f"URL: {url}\n"
            f"Score: {score}\n"
            f"Indhold: {content}"
        )
    return "\n\n".join(blocks)


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", name.strip())
    cleaned = cleaned.strip("._-")
    return cleaned or "job_research"


def plan_searches(state: AgentState, deps: AgentDependencies) -> Dict[str, Any]:
    question = state["question"]
    debug_log = _append_log(state, f"Planner started for question: {question}")

    prompt = [
        SystemMessage(
            content=(
                "Du er en query planner for et job research workflow. "
                "Lav 3 forskellige websøgninger, som samarbejder i stedet for at gentage hinanden. "
                "Den første skal være bred, den anden mere teknisk, den tredje mere lokal eller virksomhedsfokuseret. "
                "Skriv kun 3 linjer, én søgning per linje, uden numre og uden ekstra forklaring."
            )
        ),
        HumanMessage(content=f"Brugerens forespørgsel:\n{question}"),
    ]

    response = deps.llm.invoke(prompt)
    lines = [line.strip(" -*\t") for line in response.content.splitlines() if line.strip()]
    planned = []
    for line in lines:
        if line and line not in planned:
            planned.append(line)
        if len(planned) == 3:
            break

    if not planned:
        planned = [question]

    debug_log.append(f"Planner queries: {json.dumps(planned, ensure_ascii=False)}")
    return {"planned_queries": planned, "debug_log": debug_log}


def search_web(state: AgentState, deps: AgentDependencies) -> Dict[str, Any]:
    queries = state.get("planned_queries") or [state["question"]]
    combined_results: List[Dict[str, Any]] = []
    raw_batches: List[Dict[str, Any]] = []
    seen_urls = set()
    debug_log = list(state.get("debug_log", []))

    for query in queries:
        debug_log.append(f"Searching Tavily for: {query}")
        response = deps.tavily.search(
            query=query,
            max_results=deps.settings.tavily_max_results,
            include_answer=False,
            include_raw_content=False,
            search_depth="advanced",
            topic="general",
        )
        results = response.get("results", [])
        raw_batches.append({"query": query, "result_count": len(results), "results": results})

        for item in results:
            url = item.get("url", "")
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            combined_results.append(item)

    debug_log.append(f"Unique results kept: {len(combined_results)}")
    return {
        "search_results": combined_results,
        "raw_search_batches": raw_batches,
        "debug_log": debug_log,
    }


def summarize_results(state: AgentState, deps: AgentDependencies) -> Dict[str, Any]:
    results = state.get("search_results", [])
    debug_log = list(state.get("debug_log", []))

    if not results:
        debug_log.append("No search results found to summarize.")
        return {
            "search_summary": "Der blev ikke fundet nogen søgeresultater.",
            "debug_log": debug_log,
        }

    prompt = [
        SystemMessage(
            content=(
                "Du er analyse-agenten i et lille samarbejdende agent-system. "
                "Læs webresultaterne og lav et kort, faktuelt overblik over hvilke jobs, virksomheder, lokationer og krav der går igen. "
                "Peg også på overlap og forskelle mellem resultaterne. Opfind ikke noget."
            )
        ),
        HumanMessage(
            content=(
                f"Brugerens jobforespørgsel:\n{state['question']}\n\n"
                f"Webresultater:\n{_format_results(results)}\n\n"
                "Lav et kort research-overblik på dansk."
            )
        ),
    ]
    response = deps.llm.invoke(prompt)
    debug_log.append("Summary agent completed analysis.")
    return {"search_summary": response.content, "debug_log": debug_log}


def generate_answer(state: AgentState, deps: AgentDependencies) -> Dict[str, Any]:
    results = state.get("search_results", [])
    summary = state.get("search_summary", "")
    planned_queries = state.get("planned_queries", [])
    debug_log = list(state.get("debug_log", []))

    if not results:
        answer = (
            "Jeg fandt ingen brugbare jobresultater for den forespørgsel. "
            "Prøv at gøre søgningen mere specifik med titel, sted og teknologier."
        )
        debug_log.append("Writer received no results and returned fallback answer.")
        return {"answer": answer, "debug_log": debug_log}

    prompt = [
        SystemMessage(
            content=(
                "Du er skrive-agenten i et samarbejdende agent-system. "
                "Du får planlagte søgninger, research-overblik og rå resultater. "
                "Skriv på dansk. Brug kun information fra resultaterne. "
                "Lav et klart output med disse sektioner: "
                "1. Kort konklusion "
                "2. Mest relevante fund "
                "3. Gennemgående krav og mønstre "
                "4. Bedste næste søgninger "
                "5. Kilder"
            )
        ),
        HumanMessage(
            content=(
                f"Brugerens jobforespørgsel:\n{state['question']}\n\n"
                f"Planlagte søgninger:\n- " + "\n- ".join(planned_queries) + "\n\n"
                f"Research-overblik:\n{summary}\n\n"
                f"Detaljerede resultater:\n{_format_results(results)}\n\n"
                "Skriv et praktisk og overskueligt svar."
            )
        ),
    ]
    response = deps.llm.invoke(prompt)
    debug_log.append("Writer agent generated final answer.")
    return {"answer": response.content, "debug_log": debug_log}


def save_outputs(state: AgentState, deps: AgentDependencies) -> Dict[str, Any]:
    output_dir = Path(deps.settings.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = _safe_name(state.get("output_name", "job_research"))
    report_path = output_dir / f"{safe_name}.md"
    debug_path = output_dir / f"{safe_name}_debug.json"

    answer = state.get("answer", "Intet svar genereret")
    results = state.get("search_results", [])
    debug_log = list(state.get("debug_log", []))
    debug_log.append(f"Saving report to: {report_path}")
    debug_log.append(f"Saving debug log to: {debug_path}")

    report_sections = [
        f"# Job research: {state.get('output_name', safe_name)}",
        "",
        f"**Forespørgsel:** {state.get('question', '')}",
        "",
        answer,
        "",
        "## Rå links",
        "",
    ]

    for item in results:
        title = item.get("title", "Ukendt titel")
        url = item.get("url", "Ukendt URL")
        report_sections.append(f"- [{title}]({url})")

    report_path.write_text("\n".join(report_sections), encoding="utf-8")

    debug_payload = {
        "timestamp": datetime.now().isoformat(),
        "question": state.get("question"),
        "output_name": state.get("output_name"),
        "planned_queries": state.get("planned_queries", []),
        "debug_log": debug_log,
        "raw_search_batches": state.get("raw_search_batches", []),
        "search_summary": state.get("search_summary", ""),
        "result_count": len(results),
        "report_path": str(report_path),
    }
    debug_path.write_text(json.dumps(debug_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "debug_log": debug_log,
        "report_path": str(report_path),
        "debug_path": str(debug_path),
    }
