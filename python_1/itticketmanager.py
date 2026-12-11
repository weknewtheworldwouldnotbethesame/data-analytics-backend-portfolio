"""Support ticket manager: clients create; workers resolve/escalate; managers review."""
import argparse
from getpass import getpass
import sqlite3

from security import ROLES, STATUSES, TicketStore, terminal_text


def display_ticket(ticket):
    for key in ("ticket_id", "title", "description", "status", "client_name", "assigned_to", "notes"):
        print(f"{key.replace('_', ' ').title()}: {terminal_text(ticket[key])}")
    print()


def show_tickets(store, username, escalated_only=False):
    tickets = store.list_tickets(username)
    if escalated_only:
        tickets = [t for t in tickets if t["status"] == "Escalated to Manager"]
    if not tickets:
        print("No tickets found.")
    for ticket in tickets:
        display_ticket(ticket)


def update_ticket_prompt(store, username):
    ticket_id = input("Ticket ID: ")
    display_ticket(store.get_ticket(username, ticket_id))
    for number, status in enumerate(STATUSES, 1):
        print(f"{number}. {status}")
    choice = input("Status (1-4): ").strip()
    if choice not in ("1", "2", "3", "4"):
        raise ValueError("Choose a status from 1 to 4.")
    store.update_ticket(username, ticket_id, STATUSES[int(choice) - 1], input("Note: "))
    print("Ticket updated.")


def ticket_menu(store, user):
    username = user["username"]
    while True:
        print("\n1. View tickets  2. Create/update ticket  3. View escalated tickets  4. Logout")
        choice = input("Choose: ").strip()
        try:
            if choice in ("1", "3"):
                show_tickets(store, username, escalated_only=choice == "3")
            elif choice == "2" and user["user_type"] == "client":
                ticket_id = store.create_ticket(username, input("Title: "), input("Description: "))
                print(f"Ticket #{ticket_id} created.")
            elif choice == "2":
                update_ticket_prompt(store, username)
            elif choice == "4":
                return
            else:
                print("Choose an option from 1 to 4.")
        except (ValueError, PermissionError, LookupError) as error:
            print(terminal_text(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create-user", metavar="USERNAME", help="Create a local account (trusted PC owner only)")
    parser.add_argument("--role", choices=ROLES, default="client")
    args = parser.parse_args()
    try:
        store = TicketStore()
        if args.create_user:
            password = getpass("New password (15-128 characters): ")
            if password != getpass("Confirm password: "):
                raise ValueError("Passwords do not match.")
            store.create_user(args.create_user, password, args.role)
            print("Account created. No password was saved in plain text.")
            return
        print("SUPPORT TICKET MANAGER\nCreate accounts first using --create-user; see README.md.")
        for _ in range(5):
            user = store.authenticate(input("Username: "), getpass("Password: "))
            if user:
                print(f"Welcome, {terminal_text(user['username'])} ({user['user_type']}).")
                ticket_menu(store, user)
                return
            print("Sign-in failed. Check your details or wait 15 minutes and try again.")
    except ValueError as error:
        print(terminal_text(error))
    except (sqlite3.Error, OSError):
        print("The data could not be accessed. Check the local setup.")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
