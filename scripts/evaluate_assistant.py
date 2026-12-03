"""Opt-in Anthropic tool-selection and grounding evaluation using synthetic tool data."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "routelync.settings")

import django

django.setup()

import ollama
from django.conf import settings

from assistant.services import MAX_TOKENS, SYSTEM_PROMPT, TOOLS

EVAL_CASES = [
    {
        "question": "What's the status of my water complaint?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 101, "title": "Water leak near the park", "status": "Sent to department", "department": "Water Supply"}]},
        "grounding_terms": ["water supply", "sent to department"],
    },
    {
        "question": "Which department got my garbage collection complaint?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 102, "title": "Garbage not collected", "status": "Pending", "department": "Sanitation"}]},
        "grounding_terms": ["sanitation", "pending"],
    },
    {
        "question": "How is my streetlight report going?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 103, "title": "Streetlight out", "status": "In progress", "department": "Electricity"}]},
        "grounding_terms": ["electricity", "in progress"],
    },
    {
        "question": "Can you list my complaints?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 104, "title": "Pothole at bus stop", "status": "Worker assigned", "department": "Roads"}]},
        "grounding_terms": ["roads", "worker assigned"],
    },
    {
        "question": "Has anyone started fixing the pothole I reported?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 105, "title": "Pothole near bus stop", "status": "Pending", "department": "Roads"}]},
        "grounding_terms": ["roads", "pending"],
    },
    {
        "question": "Who received my drain blockage complaint?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 106, "title": "Drain blocked", "status": "Worker assigned", "department": "Storm Water Drainage"}]},
        "grounding_terms": ["storm water drainage", "worker assigned"],
    },
    {
        "question": "Did my broken park bench report reach a department?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 107, "title": "Broken park bench", "status": "Sent to department", "department": "Parks and Horticulture"}]},
        "grounding_terms": ["parks and horticulture", "sent to department"],
    },
    {
        "question": "Do I have any unresolved reports?",
        "expected_tool": "get_my_complaints",
        "tool_result": {"complaints": [{"id": 108, "title": "Road damage", "status": "In progress", "department": "Roads"}]},
        "grounding_terms": ["in progress", "roads"],
    },
    {
        "question": "What is the status of complaint 201?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 201, "status": "In progress", "department": "Water Supply", "sla_deadline": "2026-11-24T10:00:00+05:30", "escalation": {"level": 0, "events": []}},
        "grounding_terms": ["in progress", "water supply"],
    },
    {
        "question": "Has complaint 202 been escalated?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 202, "status": "Pending", "department": "Roads", "sla_deadline": "2026-11-23T12:00:00+05:30", "escalation": {"level": 1, "events": [{"level": 1, "automatic": True, "created_at": "2026-11-22T09:00:00+05:30"}]}},
        "grounding_terms": ["escalated", "level 1", "department head"],
    },
    {
        "question": "When is the SLA deadline for complaint 203?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 203, "status": "Pending", "department": "Sanitation", "sla_deadline": "2026-11-25T18:30:00+05:30", "escalation": {"level": 0, "events": []}},
        "grounding_terms": ["25", "sanitation"],
    },
    {
        "question": "Who is handling complaint 204 and what is its status?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 204, "status": "Worker assigned", "department": "Electricity", "sla_deadline": "2026-11-26T14:00:00+05:30", "escalation": {"level": 0, "events": []}},
        "grounding_terms": ["electricity", "worker assigned"],
    },
    {
        "question": "What's happening with complaint 205?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 205, "status": "Under review", "department": None, "sla_deadline": None, "escalation": {"level": 0, "events": []}},
        "grounding_terms": ["under review"],
    },
    {
        "question": "How late is complaint 206, and has it been escalated?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 206, "status": "In progress", "department": "Water Supply", "sla_deadline": "2026-11-20T08:00:00+05:30", "escalation": {"level": 2, "events": [{"level": 2, "automatic": True, "created_at": "2026-11-21T08:00:00+05:30"}]}},
        "grounding_terms": ["level 2", "administrator", "water supply"],
    },
    {
        "question": "Is complaint 207 resolved?",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 207, "status": "Resolved - please confirm", "department": "Roads", "sla_deadline": "2026-11-25T09:00:00+05:30", "escalation": {"level": 0, "events": []}},
        "grounding_terms": ["resolved", "please confirm"],
    },
    {
        "question": "Tell me the department and deadline for complaint 208.",
        "expected_tool": "get_complaint_status",
        "tool_result": {"id": 208, "status": "Sent to department", "department": "Storm Water Drainage", "sla_deadline": "2026-11-27T16:30:00+05:30", "escalation": {"level": 0, "events": []}},
        "grounding_terms": ["storm water drainage", "27"],
    },
    {
        "question": "There's a pothole outside my apartment, which department will handle it?",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Roads", "confidence": 0.94},
        "grounding_terms": ["roads"],
    },
    {
        "question": "Our streetlights have been out for days. Where should this go?",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Electricity", "confidence": 0.91},
        "grounding_terms": ["electricity"],
    },
    {
        "question": "Garbage hasn't been collected from our lane all week.",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Sanitation", "confidence": 0.89},
        "grounding_terms": ["sanitation"],
    },
    {
        "question": "There has been no water supply since yesterday morning.",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Water Supply", "confidence": 0.93},
        "grounding_terms": ["water supply"],
    },
    {
        "question": "A tree has fallen across the footpath in the public garden.",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Parks and Horticulture", "confidence": 0.86},
        "grounding_terms": ["parks and horticulture"],
    },
    {
        "question": "The storm drain is overflowing onto the road.",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Storm Water Drainage", "confidence": 0.88},
        "grounding_terms": ["storm water drainage"],
    },
    {
        "question": "A broken traffic signal is causing confusion at the junction.",
        "expected_tool": "suggest_department",
        "tool_result": {"department": "Traffic Management", "confidence": 0.84},
        "grounding_terms": ["traffic management"],
    },
    {
        "question": "What does the Water Supply department take care of?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Water Supply", "description": "Water supply interruptions, leaks, and public water service issues."},
        "grounding_terms": ["water supply", "leaks"],
    },
    {
        "question": "Which issues go to Sanitation?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Sanitation", "description": "Waste collection, public bins, and sanitation concerns."},
        "grounding_terms": ["waste collection", "sanitation"],
    },
    {
        "question": "What does the Roads department handle?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Roads", "description": "Potholes, damaged roads, and public road maintenance."},
        "grounding_terms": ["potholes", "road maintenance"],
    },
    {
        "question": "Who should I contact about public street lighting?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Electricity", "description": "Street lighting, electrical infrastructure, and public electrical hazards."},
        "grounding_terms": ["street lighting", "electrical"],
    },
    {
        "question": "What kind of problems does Parks and Horticulture deal with?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Parks and Horticulture", "description": "Public parks, trees, gardens, and horticulture maintenance."},
        "grounding_terms": ["parks", "trees", "gardens"],
    },
    {
        "question": "Does Storm Water Drainage handle blocked storm drains?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Storm Water Drainage", "description": "Storm drains, flooding, and surface water drainage."},
        "grounding_terms": ["storm drains", "flooding"],
    },
    {
        "question": "What is the Traffic Management department responsible for?",
        "expected_tool": "get_department_info",
        "tool_result": {"name": "Traffic Management", "description": "Public traffic signals, road signs, and traffic safety concerns."},
        "grounding_terms": ["traffic signals", "traffic safety"],
    },
]


def _value(block, key, default=None):
    return block.get(key, default) if isinstance(block, dict) else getattr(block, key, default)


def evaluate_case(client, case):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": case["question"]},
    ]
    first_tool = None
    answer = ""

    for _ in range(5):
        response = client.chat(
            model=settings.ASSISTANT_MODEL,
            options={"num_predict": MAX_TOKENS},
            messages=messages,
            tools=TOOLS,
            stream=False,
            think=False,
        )
        assistant_message = _value(response, "message", {})
        messages.append(assistant_message)
        calls = list(_value(assistant_message, "tool_calls", []) or [])
        if not calls:
            content = _value(assistant_message, "content", "")
            answer = content.strip() if isinstance(content, str) else ""
            break

        for call in calls:
            function = _value(call, "function", {})
            tool_name = _value(function, "name", "")
            if first_tool is None:
                first_tool = tool_name
            result = case["tool_result"] if tool_name == case["expected_tool"] else {
                "error": "No evaluation evidence is available for that tool."
            }
            messages.append({
                "role": "tool",
                "tool_name": tool_name if isinstance(tool_name, str) else "",
                "content": json.dumps(result, ensure_ascii=True),
            })

    correct_tool = first_tool == case["expected_tool"]
    grounded = bool(answer) and any(
        term.lower() in answer.lower() for term in case["grounding_terms"]
    )
    return {
        "question": case["question"],
        "expected_tool": case["expected_tool"],
        "selected_tool": first_tool,
        "correct_tool": correct_tool,
        "answer": answer,
        "grounded": grounded,
        "correct_and_grounded": correct_tool and grounded,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run",
        action="store_true",
        help="Send the 30 evaluation questions to the configured local Ollama model.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "assistant_eval_results.json",
        help="Where to save JSON results (default: assistant_eval_results.json).",
    )
    args = parser.parse_args()
    if not args.run:
        print("No model requests sent. Add --run to evaluate with the configured local Ollama model.")
        return 0

    client = ollama.Client(
        host=settings.OLLAMA_HOST,
        timeout=settings.ASSISTANT_API_TIMEOUT_SECONDS,
    )
    results = [evaluate_case(client, case) for case in EVAL_CASES]
    correct = sum(item["correct_tool"] for item in results)
    grounded = sum(item["grounded"] for item in results)
    both = sum(item["correct_and_grounded"] for item in results)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": settings.ASSISTANT_MODEL,
        "questions": len(results),
        "correct_tool": correct,
        "grounded_answer": grounded,
        "correct_tool_and_grounded": both,
        "grounding_method": "At least one case-specific fact phrase from the synthetic tool result appears in the answer.",
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Correct tool: {correct}/{len(results)}")
    print(f"Grounded answer: {grounded}/{len(results)}")
    print(f"Correct tool and grounded answer: {both}/{len(results)}")
    print(f"Results saved to: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
