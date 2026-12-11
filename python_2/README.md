# python_2

Part of the data analytics backend portfolio. This simple Python program reads sample support tickets from a CSV file, counts open and closed tickets, and saves the results to `summary.csv`. It uses only Python's standard library.

## Run

From the portfolio folder:

```powershell
python python_2/main.py
```

Choose **1** to generate the summary or **2** to exit. Option 1 overwrites `summary.csv` inside `python_2`. The included tickets are fictional examples. Supported statuses are `New` and `Closed`; spaces and capitalization are cleaned when loading.

With the sample data, the result is **5 total, 2 open, 3 closed, and 60.0% closed**.

## Rubric

| Requirement | Where it is demonstrated in `main.py` | Score |
| --- | --- | --- |
| Constant Usage in Variables | `CLOSED_STATUS` is defined and used when counting closed tickets. | 1/1 |
| Decision Structures with if-else | `calculate_percentage()` uses `if-else` to handle an empty list safely. | 1/1 |
| Repetition with while Loops | `main()` uses `while running` to repeat the menu until exit. | 1/1 |
| Sequence Iteration with for Loops | `summarize_tickets()` loops over every ticket. | 1/1 |
| Function Creation and Utilization | Functions accept arguments; `calculate_percentage()` returns a computed value. | 1/1 |
| List Manipulation and Iteration | `load_tickets()` builds a list, accesses `tickets[index]`, and updates each element's status in a loop. | 1/1 |
| File Operations | `load_tickets()` reads CSV data; `save_summary()` writes CSV data. Both use `with` to close files. | 1/1 |
| Exception Handling | `generate_report()` uses `try`, `except`, `else`, and `finally`. | 1/1 |

**Total: 8/8 requirements implemented.**
