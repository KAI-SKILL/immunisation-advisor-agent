import zipfile
import json
import re
from pathlib import Path
from datetime import datetime
from collections import Counter
import pandas as pd

RAW_ZIP = Path("data/raw/output20260400.zip")
PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)

TOPIC_PATTERNS = {
    "COVID-19": [r"\bcovid\b", r"covid[- ]?19", r"comirnaty", r"pfizer"],
    "Influenza": [r"\bflu\b", r"influenza"],
    "MMR / measles / mumps / rubella": [r"\bmmr\b", r"measles", r"mumps", r"rubella"],
    "Varicella / chickenpox / zoster": [r"varicella", r"chicken\s*pox", r"chickenpox", r"\bvzv\b", r"zoster", r"shingles"],
    "Pertussis / Tdap": [r"pertussis", r"whooping", r"\btdap\b", r"boostrix"],
    "Meningococcal": [r"meningococcal", r"\bmenb\b", r"\bmenacwy\b", r"bexsero"],
    "HPV": [r"\bhpv\b", r"gardasil"],
    "Pneumococcal": [r"pneumococcal", r"\bpcv\b", r"prevenar", r"23ppv"],
    "Hepatitis A/B": [r"hepatitis", r"\bhep[ -]?[ab]\b", r"\bhbv\b", r"\bhbig\b"],
    "RSV": [r"\brsv\b", r"respiratory syncytial"],
    "Rotavirus": [r"rotavirus", r"rotarix"],
    "BCG / TB": [r"\bbcg\b", r"tuberculosis", r"\btb\b"],
    "Tetanus / wound": [r"tetanus", r"wound"],
    "Catch-up": [r"catch[- ]?up", r"overdue", r"missed", r"behind"],
    "Pregnancy": [r"pregnan", r"gestation", r"trimester", r"breastfeed", r"lactation"],
    "Immunocompromised / special groups": [r"immunocomprom", r"immunosupp", r"transplant", r"asplenia", r"splenectomy", r"hiv", r"chemotherapy", r"dialysis"],
    "Adverse event / anaphylaxis": [r"anaphylaxis", r"allergic", r"reaction", r"adverse", r"aefi", r"rash", r"swelling"],
    "Schedule / eligibility / funding": [r"schedule", r"eligible", r"funded", r"funding", r"criteria"],
    "Cold chain / storage": [r"cold chain", r"fridge", r"storage", r"temperature", r"stored"],
}

def extract_nested_json_files(raw_zip: Path):
    records = []

    with zipfile.ZipFile(raw_zip) as outer:
        nested_zip_names = [
            name for name in outer.namelist()
            if name.endswith(".zip")
        ]

        for nested_name in nested_zip_names:
            nested_bytes = outer.read(nested_name)
            nested_path = PROCESSED / Path(nested_name).name
            nested_path.write_bytes(nested_bytes)

            with zipfile.ZipFile(nested_path) as nested:
                for json_name in nested.namelist():
                    if not json_name.endswith(".json"):
                        continue

                    data = json.loads(nested.read(json_name).decode("utf-8"))

                    file_name = Path(json_name).name
                    match = re.search(r"_(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z\.json$", file_name)
                    dt = datetime.fromisoformat(match.group(1)) if match else None

                    transcript_items = data.get("Transcript", []) or []
                    transcript_text = "\n".join(
                        item.get("Content", "")
                        for item in transcript_items
                        if item.get("Content")
                    )

                    topics = classify_topics(transcript_text)

                    conv = data.get("ConversationCharacteristics", {}) or {}

                    records.append({
                        "file_name": file_name,
                        "datetime_utc": dt.isoformat() if dt else None,
                        "date_utc": dt.date().isoformat() if dt else None,
                        "hour_utc": dt.hour if dt else None,
                        "duration_sec": (conv.get("TotalConversationDurationMillis") or 0) / 1000,
                        "talk_time_sec": ((conv.get("TalkTime", {}) or {}).get("TotalTimeMillis") or 0) / 1000,
                        "non_talk_time_sec": ((conv.get("NonTalkTime", {}) or {}).get("TotalTimeMillis") or 0) / 1000,
                        "turn_count": len(transcript_items),
                        "job_status": data.get("JobStatus"),
                        "language": data.get("LanguageCode"),
                        "redaction_output": (data.get("ContentMetadata", {}) or {}).get("Output"),
                        "topics": "; ".join(topics),
                        "transcript_preview": transcript_text[:500].replace("\n", " "),
                    })

            nested_path.unlink()

    return pd.DataFrame(records)

def classify_topics(text: str):
    text = text.lower()
    matched = []

    for topic, patterns in TOPIC_PATTERNS.items():
        if any(re.search(pattern, text) for pattern in patterns):
            matched.append(topic)

    return matched

df = extract_nested_json_files(RAW_ZIP)

df.to_csv(PROCESSED / "calls_index.csv", index=False)

volume_by_day = df.groupby("date_utc").size().reset_index(name="call_count")
volume_by_day.to_csv(PROCESSED / "volume_by_day.csv", index=False)

volume_by_hour = df.groupby("hour_utc").size().reset_index(name="call_count")
volume_by_hour.to_csv(PROCESSED / "volume_by_hour_utc.csv", index=False)

topic_counter = Counter()
for topics in df["topics"].dropna():
    for topic in topics.split("; "):
        if topic.strip():
            topic_counter[topic] += 1

topic_df = pd.DataFrame(
    topic_counter.most_common(),
    columns=["topic", "call_count"]
)
topic_df.to_csv(PROCESSED / "topic_counts.csv", index=False)

print(f"Processed {len(df)} call records")
print("Generated:")
print("- data/processed/calls_index.csv")
print("- data/processed/volume_by_day.csv")
print("- data/processed/volume_by_hour_utc.csv")
print("- data/processed/topic_counts.csv")