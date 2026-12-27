# Pit Wall: an F1 question-answering agent built on Claude

Ask a plain-English Formula 1 question. A Claude agent explores a SQLite database of
F1 results, writes and runs read-only SQL, checks its result, and answers with the query it used.

> TODO: 2-minute demo GIF here

## How it works

```
question -> Claude (tools: list_tables, describe_table, run_sql)
         -> tool calls run locally against a READ-ONLY SQLite database
         -> results go back to Claude -> repeat (max 8 tool calls) -> answer + SQL
```

## Safety guardrails
- Database opened in SQLite read-only mode (writes fail even if the guard is bypassed)
- Only single SELECT/WITH statements allowed; write keywords rejected
- Results capped at 200 rows; query timeout; table names validated against the schema
- Agent stops after 8 tool calls

## Evaluation
> TODO: pass rate on the 20-question eval set, average tool calls, tokens and cost per question.

## A failure I found and fixed
> TODO: the question it got wrong, why, the fix, and the before/after score.

## Run it
```bash
pip install -r requirements.txt
cp .env.example .env                 # add your Anthropic API key
python scripts/load_data.py          # after putting the Kaggle CSVs in data/raw/
python run.py "Which driver has the most wins?"
python evals/run_evals.py
pytest                               # offline tests, no API key needed
```

## Data
Formula 1 World Championship dataset (Ergast-style CSVs) from Kaggle.
