# Pit Wall: an F1 question-answering agent built on Claude

Ask a plain-English Formula 1 question. A Claude agent explores a SQLite database of
F1 results, writes and runs read-only SQL, checks its result, and answers with the query it used.

![Pit Wall answering a question about Ferrari's race wins](docs/demo.gif)

_Pit Wall spots that one 1956 race would be counted twice and answers 250, not 251. Waiting time is sped up._

## How it works

```
question -> Claude (tools: list_tables, describe_table, run_sql)
         -> tool calls run locally against a READ-ONLY SQLite database
         -> results go back to Claude -> repeat (max 8 tool calls) -> answer + SQL
```

## Safety guardrails

- Database opened in SQLite read-only mode (writes fail even if the guard is bypassed)
- Only single SELECT/WITH statements allowed; write keywords rejected
- Results capped at 200 rows; table names validated against the schema
- After 8 tool calls, the agent gets one final turn to answer with what it has found

## Evaluation

20 questions. I checked the answers to 18 of them by running SQL against the database. The other two can't be answered from the data, to test whether the agent admits it.

| Run | What changed before it                                         | Passed | Cost  |
| --- | -------------------------------------------------------------- | ------ | ----- |
| 1   | First version                                                  | 17/20  | $0.35 |
| 2   | Fixed the grader; agent gets a final turn at the tool-call cap | 19/20  | $0.36 |
| 3   | Reworded one ambiguous question                                | 19/20  | $0.38 |
| 4   | Told the agent its tool-call budget                            | 20/20  | $0.36 |

Final run (Claude Sonnet 5.5): about 5 tool calls, 5,900 input tokens, 640 output tokens and $0.02 per question.

## A failure I found and fixed

When I asked Pit Wall which driver had the most DNFs (did not finish) in 2026, it used all 8 of its tool calls and gave no answer.

My first fix was to give it one last turn to answer with what it had already found. It passed once, then failed on the next run. This time it said it had run out of calls before the main count and wouldn't guess.

The real problem was that it didn't know it had a limit. So for my second fix, I told it the limit and to run the main query early.

To check it, I ran the question 5 times and it passed all 5. Then the full evaluation passed 20 out of 20.

## How I used Claude

I built this with Claude as my coding tutor. Claude wrote most of the code and many of the SQL queries. I added the changes step by step, ran the queries, tests and evals myself, and worked through each failure with Claude until I understood it.

## What I'd improve next

- Test on new questions. I fixed problems using these same 20, so 20/20 may be optimistic.
- Tell the agent today's date. It sometimes warns that past races may be in the future.
- Stop slow queries. Nothing limits how long a query can run yet.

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
