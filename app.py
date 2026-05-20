import os
import re
from dotenv import load_dotenv
import streamlit as st
from azure.identity import DefaultAzureCredential
from azure.ai.agents import AgentsClient

# =============================
# Load environment variables
# =============================
load_dotenv()

PROJECT_ENDPOINT = os.getenv("PROJECT_ENDPOINT")
AGENT_ID = os.getenv("AZURE_AGENT_ID")


# =============================
# Streamlit page config
# =============================
st.set_page_config(
    page_title="Immunisation Guidelines Advisor Agent",
    layout="wide",
)


# =============================
# Session state
# =============================
if "question" not in st.session_state:
    st.session_state.question = ""

if "last_result" not in st.session_state:
    st.session_state.last_result = None


def set_question(text: str):
    st.session_state.question = text
    st.session_state.last_result = None


def clear_question():
    st.session_state.question = ""
    st.session_state.last_result = None


# =============================
# Agent client
# =============================
@st.cache_resource
def get_agent_client():
    if not PROJECT_ENDPOINT:
        raise ValueError("PROJECT_ENDPOINT is missing in .env")

    return AgentsClient(
        endpoint=PROJECT_ENDPOINT,
        credential=DefaultAzureCredential(),
    )


def get_latest_agent_answer(client: AgentsClient, thread_id: str) -> str:
    messages = client.messages.list(
        thread_id=thread_id,
        order="desc",
        limit=10,
    )

    for msg in messages:
        role = str(getattr(msg, "role", "")).lower()

        if "assistant" not in role and "agent" not in role:
            continue

        text_parts = []

        for text_message in getattr(msg, "text_messages", []) or []:
            value = getattr(getattr(text_message, "text", None), "value", None)
            if value:
                text_parts.append(value)

        if text_parts:
            return "\n\n".join(text_parts).strip()

    return "[No assistant answer returned]"


def ask_agent(question: str) -> dict:
    if not AGENT_ID:
        raise ValueError("AZURE_AGENT_ID is missing in .env")

    client = get_agent_client()
    thread = client.threads.create()

    user_message = (
        f"{question.strip()}\n\n"
        "Please answer concisely using this exact format: Answer, Source used, Safety note. "
        "Keep the answer complete but avoid unnecessary detail. "
        "For current schedule questions, prefer the current National Immunisation Schedule, not historical appendix tables."
    )

    client.messages.create(
        thread_id=thread.id,
        role="user",
        content=user_message,
    )

    run = client.runs.create_and_process(
        thread_id=thread.id,
        agent_id=AGENT_ID,
        temperature=0,
        max_completion_tokens=1600,
    )

    answer = get_latest_agent_answer(client, thread.id)

    return {
        "thread_id": thread.id,
        "run_status": str(run.status),
        "answer": answer,
    }


# =============================
# Text cleaning and parsing
# =============================
def clean_foundry_citations(text: str) -> str:
    """
    Remove Foundry-style inline citation markers from displayed text.

    Examples removed:
    - 【4:0†source】
    - [4:0†source]
    - 【4:12†source】
    - [4:12†source]
    """
    if not text:
        return ""

    # Remove normal Foundry markers.
    text = re.sub(r"【\s*\d+:\d+\s*†\s*source\s*】", "", text)
    text = re.sub(r"\[\s*\d+:\d+\s*†\s*source\s*\]", "", text)

    # Remove more general source markers if formatting differs slightly.
    text = re.sub(r"【[^】]*?source[^】]*?】", "", text)
    text = re.sub(r"\[[^\]]*?source[^\]]*?\]", "", text)

    # Clean punctuation and whitespace left behind.
    text = re.sub(r"\s+([.,;:])", r"\1", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def remove_section_label(text: str, label: str) -> str:
    text = text.strip()

    if text.lower().startswith(label.lower()):
        return text[len(label):].strip()

    return text


def split_answer_sections(answer: str) -> dict:
    """
    Split agent response into Answer / Source used / Safety note sections.
    The raw answer is still preserved in Run details.
    """
    sections = {
        "answer": answer.strip(),
        "source": "",
        "safety": "",
    }

    clean_answer = answer.strip()
    clean_answer = remove_section_label(clean_answer, "Answer:")

    if "Source used:" in clean_answer:
        before_source, after_source = clean_answer.split("Source used:", 1)
        sections["answer"] = before_source.strip()

        if "Safety note:" in after_source:
            source_text, safety_text = after_source.split("Safety note:", 1)
            sections["source"] = source_text.strip()
            sections["safety"] = safety_text.strip()
        else:
            sections["source"] = after_source.strip()

    elif "Safety note:" in clean_answer:
        before_safety, safety_text = clean_answer.split("Safety note:", 1)
        sections["answer"] = before_safety.strip()
        sections["safety"] = safety_text.strip()

    else:
        sections["answer"] = clean_answer

    sections["answer"] = clean_foundry_citations(
        remove_section_label(sections["answer"], "Answer:")
    )
    sections["source"] = clean_foundry_citations(
        remove_section_label(sections["source"], "Source used:")
    )
    sections["safety"] = clean_foundry_citations(
        remove_section_label(sections["safety"], "Safety note:")
    )

    return sections


def is_incomplete(run_status: str) -> bool:
    return "incomplete" in run_status.lower()


# =============================
# Sidebar
# =============================
with st.sidebar:
    st.markdown("## Prototype")

    st.markdown("**Backend**")
    st.caption("Microsoft Foundry Agent")

    st.markdown("**Model**")
    st.caption("gpt-4o-mini")

    st.markdown("**Retrieval**")
    st.caption("File Search over approved guidance")

    st.markdown("**Azure AI Search**")
    st.caption("Not used")

    st.divider()

    st.markdown("## Example questions")
    st.caption("Click a question to copy it into the input box.")

    example_groups = {
        "Schedule and eligibility": [
            "What is the National Immunisation Schedule for a 6-week-old infant?",
            "Is influenza vaccine funded for a child under 1 year old?",
            "What vaccines are given at 65 years?",
        ],
        "Pregnancy and special groups": [
            "What is the pregnancy guidance for Tdap vaccination?",
            "What is the guidance for varicella exposure in a pregnant non-immune person?",
            "What additional vaccination considerations apply to immunocompromised individuals?",
        ],
        "Safety and post-exposure": [
            "What is the anaphylaxis response after vaccination?",
            "What is the guidance for varicella post-exposure in an immunocompetent child?",
            "I have a vague patient case but no details. Can you tell me what vaccine they need?",
        ],
    }

    for group_name, questions in example_groups.items():
        with st.expander(group_name, expanded=True):
            for i, example in enumerate(questions):
                st.button(
                    example,
                    key=f"example_{group_name}_{i}",
                    use_container_width=True,
                    on_click=set_question,
                    args=(example,),
                )


# =============================
# Main page
# =============================
st.title("Immunisation Guidelines Advisor Agent")

st.caption(
    "Proof-of-concept tool for retrieving and summarising New Zealand immunisation guidance. "
    "Clinical judgement remains with qualified health professionals."
)

left_col, right_col = st.columns([2, 1])

with left_col:
    st.subheader("Advisor question")

    st.text_area(
        label="Enter an immunisation guidance question",
        key="question",
        height=150,
        placeholder="Example: What is the anaphylaxis response after vaccination?",
        label_visibility="collapsed",
    )

    button_col1, button_col2 = st.columns([1, 1])

    with button_col1:
        ask_button = st.button(
            "Ask Agent",
            type="primary",
            use_container_width=True,
        )

    with button_col2:
        st.button(
            "Clear",
            use_container_width=True,
            on_click=clear_question,
        )

with right_col:
    st.subheader("Safe-use reminder")
    st.info(
        "This prototype supports clinical advisors by retrieving approved guidance. "
        "It does not replace qualified clinical judgement."
    )

    st.subheader("Expected behaviour")
    st.markdown(
        """
        - Use approved uploaded guidance only
        - Provide source citations
        - Avoid unsupported clinical claims
        - Ask for clarification when patient context is insufficient
        """
    )


# =============================
# Ask Agent action
# =============================
if ask_button:
    if not st.session_state.question.strip():
        st.warning("Enter a question first, or choose one from the sidebar.")
    else:
        with st.spinner("Retrieving guidance and generating answer..."):
            try:
                result = ask_agent(st.session_state.question.strip())
                st.session_state.last_result = result
            except Exception as e:
                st.error("The agent call failed.")
                st.exception(e)


# =============================
# Display result
# =============================
if st.session_state.last_result:
    result = st.session_state.last_result
    sections = split_answer_sections(result["answer"])

    st.divider()

    st.header("Response")

    if is_incomplete(result["run_status"]):
        st.warning(
            "The answer may be incomplete because the model stopped before finishing. "
            "Try asking a narrower question, or increase max_completion_tokens slightly."
        )

    st.subheader("Answer")
    st.success(sections["answer"], icon=None)

    if sections["source"]:
        st.subheader("Source used")
        st.info(sections["source"], icon=None)

    if sections["safety"]:
        st.subheader("Safety note")
        st.warning(sections["safety"], icon=None)

    with st.expander("Run details"):
        st.write(f"Run status: `{result['run_status']}`")
        st.write(f"Thread ID: `{result['thread_id']}`")
        st.write("Raw answer:")
        st.code(result["answer"])