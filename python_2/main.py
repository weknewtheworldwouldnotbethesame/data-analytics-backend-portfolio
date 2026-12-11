"""python_2 - Data analytics backend portfolio."""

import csv
from pathlib import Path


DATA_FOLDER = Path(__file__).resolve().parent
CLOSED_STATUS = "Closed"


def load_tickets(file_path):
    """Read the CSV into a list and clean each ticket's status."""
    with open(file_path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or "status" not in reader.fieldnames:
            raise ValueError("The CSV must include a status column.")
        tickets = list(reader)

    for index in range(len(tickets)):
        status = tickets[index]["status"]
        if status is None or status.strip().lower() not in ("new", "closed"):
            raise ValueError("Each ticket status must be New or Closed.")
        tickets[index]["status"] = status.strip().title()
    return tickets


def calculate_percentage(part, total):
    """Return a percentage, including when the file has no tickets."""
    if total > 0:
        return round(part / total * 100, 2)
    else:
        return 0.0


def summarize_tickets(tickets):
    """Count closed tickets and return the computed summary."""
    closed_count = 0
    for ticket in tickets:
        if ticket["status"] == CLOSED_STATUS:
            closed_count += 1

    total = len(tickets)
    return {
        "total_tickets": total,
        "open_tickets": total - closed_count,
        "closed_tickets": closed_count,
        "closed_percentage": calculate_percentage(closed_count, total),
    }


def save_summary(summary, file_path):
    """Write one row of analytics to a CSV file."""
    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary))
        writer.writeheader()
        writer.writerow(summary)


def generate_report(input_path, output_path):
    """Handle file errors and report the outcome of each attempt."""
    try:
        tickets = load_tickets(input_path)
        summary = summarize_tickets(tickets)
        save_summary(summary, output_path)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Could not generate report: {error}")
    else:
        for name, value in summary.items():
            print(f"{name.replace('_', ' ').title()}: {value}")
        print(f"Saved to {output_path}")
    finally:
        print("Report attempt finished.")


def main():
    print("python_2 - Data analytics backend portfolio")
    running = True
    while running:
        print("\n1. Generate ticket summary\n2. Exit")
        choice = input("Choose 1 or 2: ").strip()
        if choice == "1":
            generate_report(DATA_FOLDER / "tickets.csv", DATA_FOLDER / "summary.csv")
        elif choice == "2":
            running = False
        else:
            print("Please enter 1 or 2.")


if __name__ == "__main__":
    main()
