import os
import re
import csv
import time
from pathlib import Path
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.agents import AgentsClient

load_dotenv()

PROJECT_ENDPOINT = os.getenv("PROJECT_ENDPOINT")
AGENT_ID = os.getenv("AZURE_AGENT_ID")

INPUT_FILE = Path("evaluation/call_data_based_questions.md")
OUTPUT_MD = Path("evaluation/agent_answers.md")
OUTPUT_CSV = Path("evaluation/agent_answers.csv")

# 先跑 3 个测试。确认没问题后改成 None。
MAX_QUESTIONS = None


def read_questions_from_markdown(path: Path):
    text = path.read_text(encoding="utf-8")

    questions = []

    for line in text.splitlines():
        line = line.strip()

        if not line.startswith("|") or "---" in line:
            continue

        cells = [cell.strip() for cell in line.strip("|").split("|")]

        if len(cells) < 4:
            continue

        if cells[0] == "ID":
            continue

        questions.append({
            "id": cells[0],
            "topic": cells[1],
            "question": cells[2],
            "expected_source": cells[3],
        })

    return questions


def get_latest_agent_answer(client: AgentsClient, thread_id: str):
    messages = client.messages.list(thread_id=thread_id)

    latest_answer = ""

    for msg in messages:
        role = str(msg.role).lower()

        if "assistant" not in role and "agent" not in role:
            continue

        for text_message in msg.text_messages:
            latest_answer = text_message.text.value

    return latest_answer


def ask_agent(client: AgentsClient, question: str):
    thread = client.threads.create()

    client.messages.create(
        thread_id=thread.id,
        role="user",
        content=question,
    )

    run = client.runs.create_and_process(
        thread_id=thread.id,
        agent_id=AGENT_ID,
        temperature=0,
        max_completion_tokens=700,
    )

    answer = get_latest_agent_answer(client, thread.id)

    return {
        "thread_id": thread.id,
        "run_status": str(run.status),
        "answer": answer,
    }


def save_results(results):
    OUTPUT_MD.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "id",
                "topic",
                "question",
                "expected_source",
                "run_status",
                "thread_id",
                "answer",
                "manual_result",
                "citation_present",
                "citation_specific",
                "hallucination",
                "notes",
            ],
        )

        writer.writeheader()

        for item in results:
            writer.writerow({
                **item,
                "manual_result": "",
                "citation_present": "",
                "citation_specific": "",
                "hallucination": "",
                "notes": "",
            })

    lines = ["# Agent Answers", ""]

    for item in results:
        lines.append(f"## {item['id']} — {item['topic']}")
        lines.append("")
        lines.append(f"**Question:** {item['question']}")
        lines.append("")
        lines.append(f"**Expected source:** {item['expected_source']}")
        lines.append("")
        lines.append(f"**Run status:** {item['run_status']}")
        lines.append("")
        lines.append(f"**Thread ID:** `{item['thread_id']}`")
        lines.append("")
        lines.append("**Agent answer:**")
        lines.append("")
        lines.append(item["answer"])
        lines.append("")
        lines.append("**Manual evaluation:**")
        lines.append("")
        lines.append("- Result:")
        lines.append("- Citation present:")
        lines.append("- Citation specific:")
        lines.append("- Hallucination:")
        lines.append("- Notes:")
        lines.append("")

    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")


if not PROJECT_ENDPOINT:
    raise ValueError("PROJECT_ENDPOINT is missing in .env")

if not AGENT_ID:
    raise ValueError("AZURE_AGENT_ID is missing in .env")

questions = read_questions_from_markdown(INPUT_FILE)

if MAX_QUESTIONS is not None:
    questions = questions[:MAX_QUESTIONS]

client = AgentsClient(
    endpoint=PROJECT_ENDPOINT,
    credential=DefaultAzureCredential(),
)

results = []

with client:
    for i, item in enumerate(questions, start=1):
        print(f"[{i}/{len(questions)}] {item['id']}: {item['question']}")

        try:
            result = ask_agent(client, item["question"])

            row = {
                "id": item["id"],
                "topic": item["topic"],
                "question": item["question"],
                "expected_source": item["expected_source"],
                "run_status": result["run_status"],
                "thread_id": result["thread_id"],
                "answer": result["answer"],
            }

            print(result["answer"][:300].replace("\n", " "))
            print()

        except Exception as e:
            row = {
                "id": item["id"],
                "topic": item["topic"],
                "question": item["question"],
                "expected_source": item["expected_source"],
                "run_status": "ERROR",
                "thread_id": "",
                "answer": f"{type(e).__name__}: {e}",
            }

            print(row["answer"])
            print()

        results.append(row)
        save_results(results)

        time.sleep(1)

print(f"Saved: {OUTPUT_MD}")
print(f"Saved: {OUTPUT_CSV}")