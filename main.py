import imaplib
import sys

from imap_utils import get_folders, migrate_emails, quote_mailbox

# Configuration
source_server = 'imap.source-email.com'
source_port = 993
source_username = 'source_username'
source_password = 'source_password'

destination_server = 'imap.destination-email.com'
destination_port = 993
destination_username = 'destination_username'
destination_password = 'destination_password'

def connect_to_imap(server, port, username, password):
    try:
        connection = imaplib.IMAP4_SSL(server, port)
        connection.login(username, password)
        return connection
    except imaplib.IMAP4.error as e:
        print(f"Unable to connect to server {server}. Error: {e}")
        sys.exit(1)

def main():
    source_connection = connect_to_imap(source_server, source_port, source_username, source_password)
    destination_connection = connect_to_imap(destination_server, destination_port, destination_username, destination_password)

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
