import imaplib
import argparse
import sys

from imap_utils import get_folders, migrate_emails, quote_mailbox

def connect_to_imap(server, port, username, password):
    try:
        connection = imaplib.IMAP4_SSL(server, port)
        connection.login(username, password)
        return connection
    except imaplib.IMAP4.error as e:
        print(f"Unable to connect to server {server}. Error: {e}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description='IMAP email migration script')
    parser.add_argument('--host1', required=True, help='Source IMAP server')
    parser.add_argument('--port1', type=int, default=993, help='Source IMAP server port')
    parser.add_argument('--user1', required=True, help='Source IMAP username')
    parser.add_argument('--password1', required=True, help='Source IMAP password')

    parser.add_argument('--host2', required=True, help='Destination IMAP server')
    parser.add_argument('--port2', type=int, default=993, help='Destination IMAP server port')
    parser.add_argument('--user2', required=True, help='Destination IMAP username')
    parser.add_argument('--password2', required=True, help='Destination IMAP password')

    args = parser.parse_args()

    source_connection = connect_to_imap(args.host1, args.port1, args.user1, args.password1)
    destination_connection = connect_to_imap(args.host2, args.port2, args.user2, args.password2)

    source_folders = get_folders(source_connection)

    for folder in source_folders:
        print(f"Migrating folder: {folder}")
        try:
            destination_connection.create(quote_mailbox(folder))
        except Exception:
            print(f"Folder {folder} might already exist in the destination account")
        
        migrate_emails(source_connection, destination_connection, folder)

    # Logout
    source_connection.logout()
    destination_connection.logout()
    print("Migration completed successfully")

if __name__ == "__main__":
    main()
