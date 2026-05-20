# Immunisation Guidelines Advisor Agent

## Project goal

A proof-of-concept advisor agent that helps IMAC clinical advisors retrieve and summarise New Zealand immunisation guidance with clear citations.

## Architecture

- Microsoft Foundry Agent
- gpt-4o-mini deployment
- File Search / Knowledge over approved immunisation guidance
- No Azure AI Search, to control cost
- No fine-tuning

## Data sources

Clinical answer source:

- Immunisation Handbook 2026 v2

Evaluation / analysis source:

- Anonymised call transcript metadata and topic analysis
- Call-data-informed evaluation questions

The agent does not use call transcripts as clinical knowledge.

## Evaluation

We evaluated the agent on 12 call-data-informed questions across:

- influenza eligibility
- catch-up immunisation
- varicella post-exposure
- pregnancy
- COVID-19
- MMR
- immunocompromised groups
- pneumococcal vaccination
- hepatitis B
- Tdap in pregnancy
- anaphylaxis

## Safety approach

- Use only approved uploaded guidance
- Cite sources
- Say when guidance is unclear
- Do not provide autonomous clinical advice
- Final judgement remains with qualified health professionals

## How to use

1. Clone the repository
   Open PowerShell and go to the folder where you want to save the project.

```powershell
cd <your-local-projects-folder>
git clone <your-repo-url>
cd <repo-folder>
```

Example:

```powershell
git clone <your-repo-url>
cd immunisation-advisor-agent
```

Open the project in VS Code:

```powershell
code .
```

---

2. Check Python version
   Python 3.11 is recommended.

```powershell
python --version
```

Expected:

```text
Python 3.11.x
```

If Python is missing or the version is incompatible, install Python 3.11 and reopen PowerShell.

3. Create a virtual environment
   From the project root:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

After activation, the terminal should show:

```text
(.venv) PS ...
```

If Anaconda base is also active and the terminal shows:

```text
(.venv) (base) PS ...
```

that is usually still usable. To make it cleaner:

```powershell
conda deactivate
.\.venv\Scripts\Activate.ps1
```

---

4. Install dependencies
   Install the required Python packages:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `requirements.txt` is missing or incomplete, install the core packages manually:

```powershell
python -m pip install streamlit azure-ai-agents azure-identity python-dotenv pandas openai requests rich
```

Check installation:

```powershell
python -m pip show streamlit azure-ai-agents azure-identity python-dotenv
```

---

5. Create the `.env` file
   The `.env` file stores local configuration. It must not be uploaded to GitHub.
   Create it in the project root:

```powershell
New-Item .env -ItemType File
notepad .env
```

Add the following values:

```env
PROJECT_ENDPOINT=<your-project-endpoint>
AZURE_AGENT_ID=<your-agent-id>
```

Example format:

```env
PROJECT_ENDPOINT=<your-foundry-project-endpoint>
AZURE_AGENT_ID=<your-agent-id>
```

Important:
`PROJECT_ENDPOINT` is the Microsoft Foundry project endpoint.
`AZURE_AGENT_ID` is the Foundry Agent ID, usually starting with `asst_`.
Do not use the `openai.azure.com` endpoint here.
Do not upload `.env` to GitHub.

---

6. Confirm `.gitignore`
   Make sure `.gitignore` contains:

```gitignore
# Environment / secrets
.env
.env.*
!.env.example

# Python virtual environment
.venv/

# Python cache
__pycache__/
*.pyc

# Data files
data/*
!data/README.md

# Zip / raw exports
*.zip

# OS/editor
.vscode/
.DS_Store
```

Check whether `.env` is ignored:

```powershell
git check-ignore -v .env
```

## Expected output should mention `.gitignore`.

7. Install Azure CLI
   Check whether Azure CLI is available:

```powershell
az --version
```

If `az` is not recognised, install Azure CLI:

```powershell
winget install --exact --id Microsoft.AzureCLI
```

After installation, close and reopen PowerShell.
Check again:

```powershell
az --version
```

If it is still not recognised, temporarily add Azure CLI to PATH:

```powershell
$env:Path += ";C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin"
az --version
```

---

8. Log in to Azure
   Log in:

```powershell
az login
```

A browser window should open. Complete the login using your University / Azure account.
Check the active account:

```powershell
az account show
```

Set the correct subscription:

```powershell
az account set --subscription "uoa-mai-hackathon-2026"
```

Check again:

```powershell
az account show
```

---

9. Confirm `.env` is loaded correctly
   Run this from the project root:

```powershell
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('PROJECT_ENDPOINT=', os.getenv('PROJECT_ENDPOINT')); print('AZURE_AGENT_ID=', os.getenv('AZURE_AGENT_ID'))"
```

Expected output:

```text
PROJECT_ENDPOINT= https://...
AZURE_AGENT_ID= asst_...
```

If either value is `None`, check:
`.env` is in the project root
variable names are exactly `PROJECT_ENDPOINT` and `AZURE_AGENT_ID`
there are no extra spaces around the variable names
Correct location:

```text
Hackathon_VS/.env
```

Wrong location:

```text
Hackathon_VS/Test/.env
```

---

10. Run the Streamlit app
    From the project root:

```powershell
python -m streamlit run app.py
```

The browser should open automatically.
If it does not open, copy the local URL from the terminal. It is usually:

```text
http://localhost:8501
```

---

11. Use the app
    In the Streamlit UI:
    Choose an example question from the sidebar, or type a question manually.
    Click `Ask Agent`.
    Wait for the agent response.
    Review:
    Answer
    Source used
    Safety note
    Run details
    Example questions:

```text
What is the National Immunisation Schedule for a 6-week-old infant?
```

```text
Is influenza vaccine funded for a child under 1 year old?
```

```text
What is the guidance for varicella exposure in a pregnant non-immune person?
```

```text
What is the anaphylaxis response after vaccination?
```

---

12. Stop the app
    To stop Streamlit, go to the terminal running the app and press:

```text
Ctrl + C
```

If PowerShell asks:

```text
Terminate batch job (Y/N)?
```

type:

```powershell
Y
```

Then press Enter.
Closing the browser tab does not stop the app. The app must be stopped from the terminal.

---

13. Check whether the app is still running
    After stopping the app:

```powershell
Get-Process python
```

If no Python process is found, the app has stopped.
If Python is still running and you need to stop it:

```powershell
Get-Process python | Stop-Process
```

## Use this carefully because it stops all Python processes.

14. Exit the virtual environment
    When finished:

```powershell
deactivate
```

If Anaconda base is still active:

```powershell
conda deactivate
```

---

15. Azure logout
    If this is your own computer, you do not need to log out of Azure every time.
    If this is a shared, public, or lab computer, log out:

```powershell
az logout
```

Optional:

```powershell
az account clear
```

---

16. Quick restart workflow
    For future runs, use this shorter sequence:

```powershell
cd <your-local-projects-folder>\Hackathon_VS

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

az account set --subscription "uoa-mai-hackathon-2026"

python -m streamlit run app.py
```

Stop with:

```text
Ctrl + C
```

---

17. Project structure
    Recommended structure:

```text
Hackathon_VS/
├─ app.py
├─ README.md
├─ requirements.txt
├─ .gitignore
├─ .env.example
├─ prompts/
│  └─ agent_instructions.txt
├─ evaluation/
│  ├─ call_data_based_questions.md
│  └─ agent_answers_filled.md
├─ scripts/
│  ├─ analyse_call_data.py
│  └─ run_agent_questions.py
├─ notes/
│  ├─ data_summary.md
│  └─ demo_script.md
└─ data/
   └─ README.md
```

Do not commit:

```text
.env
.venv/
data/raw/
data/processed/
*.zip
raw transcript JSON files
```

---

18. Cost control
    Each team has limited Azure credit. Use the app carefully.
    Recommended rules:
    Use only `gpt-4o-mini`.
    Do not use Azure AI Search.
    Do not fine-tune models.
    Do not upload anonymised call transcripts into Agent Knowledge.
    Use call transcripts only to create evaluation questions.
    Keep answers concise.
    Avoid repeatedly running the same question unnecessarily.
    Do not run large batch tests unless required.

---

19. Data safety
    Do not enter real patient information into the app.
    Do not enter:
    Real names
    NHI numbers
    phone numbers
    email addresses
    home addresses
    dates of birth
    identifiable clinical details
    Use generic clinical questions only.
    Safe example:

```text
What is the guidance for varicella exposure in a pregnant non-immune person?
```

Unsafe example:

```text
Patient Jane Smith, born 12/03/1995, NHI XXXX123, was exposed to chickenpox...
```

---

20. Troubleshooting
    Problem: `az` is not recognised
    Close and reopen PowerShell after installing Azure CLI.
    If still broken:

```powershell
$env:Path += ";C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin"
az --version
```

Problem: `.env` values are `None`
Check that `.env` is in the project root:

```powershell
dir .env
notepad .env
```

Make sure the variable names are exactly:

```env
PROJECT_ENDPOINT=...
AZURE_AGENT_ID=...
```

Problem: Agent call failed
Check Azure login:

```powershell
az account show
```

If needed:

```powershell
az login
az account set --subscription "uoa-mai-hackathon-2026"
```

Problem: Streamlit says `st.session_state.question cannot be modified`
Do not directly modify `st.session_state.question` after the text area widget is created.
Use `on_click` callback functions for example-question buttons and the clear button.
Problem: Answer is incomplete
Open `Run details`.
If the status is:

```text
RunStatus.INCOMPLETE
```

the answer may have been cut off by token limits.
Options:
Ask a narrower question.
Keep the prompt concise.
Increase `max_completion_tokens` slightly in `app.py`.
Current recommended setting:

```python
max_completion_tokens=1600
```

Problem: Source markers look strange
The app removes Foundry inline citation markers such as:

```text
[4:2†source]
【4:2†source】
```

The human-readable source remains under `Source used`.
If these markers still appear, check that `clean_foundry_citations()` exists in `app.py` and is called inside `split_answer_sections()`.

---

21. Updating the repository
    After making changes:

```powershell
git status
git add .
git status
git commit -m "Update app and documentation"
git push
```

Before every commit, check that sensitive files are not staged:

```powershell
git status
```

Do not commit:

```text
.env
.venv/
data/
*.zip
```
