import argparse
import json

from .graph import build_graph



def main() -> None:
    parser = argparse.ArgumentParser(description="AI job research agent med LangGraph, Tavily og Gemini")
    parser.add_argument("output_name", help="Filnavn/base name til output, fx 'python_jobs_odense'")
    parser.add_argument("query", help="Beskrivelse af hvad der skal søges efter")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Vis hele state som JSON i stedet for kun det færdige svar",
    )
    args = parser.parse_args()

    app = build_graph()
    result = app.invoke({"output_name": args.output_name, "question": args.query, "debug_log": []})

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print("\n=== AI Job Research Agent ===\n")
    print(f"Report fil: {result.get('report_path', 'ikke oprettet')}")
    print(f"Debug fil:  {result.get('debug_path', 'ikke oprettet')}\n")
    print(result.get("answer", "Intet svar genereret"))


if __name__ == "__main__":
    main()
