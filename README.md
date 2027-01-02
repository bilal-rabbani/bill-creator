# bill-creator

Edit a Word bill, then download it as Word or PDF. Built with Streamlit, python-docx, LibreOffice, LangGraph and Groq.

## Use
1. Upload a `.docx` bill.
2. Edit the table, or type an instruction and approve it.
3. Check the updated bill and warnings.
4. Click **Prepare Word and PDF**, then download.

## Run
    pip install -r requirements.txt
    streamlit run app.py

PDF export needs LibreOffice (see `packages.txt`).

## Settings
| Name | Purpose |
|---|---|
| `GROQ_API_KEY` | Enables typed instructions |
| `APP_PASSWORD` | Asks for a password; always set it when hosted |

## Privacy
Only the typed instruction and column names go to Groq. A hosted app receives the whole bill on the host's server.
Never commit real bills or keys.

## Bill template
One item table with Description, Quantity, Rate and Amount columns, a total row, and `To,`, `Project:`, `Bill No.` and `Date:` above it.

## Tests
    pytest
    PYTHONPATH=. python scripts/eval_ai.py

Reports are in `evaluation/results/`.
