import imaplib
import re
import sys

_LIST_LINE_RE = re.compile(
    r'^\((?P<flags>[^)]*)\)\s+(?P<delim>"(?:\\.|[^"\\])*"|NIL|\S+)\s+(?P<mailbox>.+?)\s*$',
    re.IGNORECASE,
)


def _decode_imap_bytes(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _unquote_mailbox(raw_mailbox):
    if len(raw_mailbox) >= 2 and raw_mailbox.startswith('"') and raw_mailbox.endswith('"'):
        inner = raw_mailbox[1:-1]
        return re.sub(r'\\(["\\])', r"\1", inner)
    return raw_mailbox


def quote_mailbox(folder):
    """Quote an IMAP mailbox name when it contains whitespace or special characters."""
    if not folder:
        return '""'
    if any(ch.isspace() or ch in '"(){%*\\' for ch in folder):
        escaped = folder.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return folder


def parse_imap_list_entry(raw_entry):
    """Extract a selectable mailbox name from an imaplib LIST response item, or return None."""
    if raw_entry is None:
        return None

    if isinstance(raw_entry, tuple):
        if len(raw_entry) < 2:
            return None
        header = _decode_imap_bytes(raw_entry[0])
        flags_match = re.match(r"^\(([^)]*)\)", header.strip())
        if flags_match and "\\noselect" in flags_match.group(1).lower().split():
            return None
        mailbox = _decode_imap_bytes(raw_entry[1])
        return mailbox or None

    line = _decode_imap_bytes(raw_entry).strip()
    if not line or line == ")":
        return None

    match = _LIST_LINE_RE.match(line)
    if not match:
        return None

    flags = match.group("flags").lower().split()
    if "\\noselect" in flags:
        return None

    mailbox = _unquote_mailbox(match.group("mailbox").strip())
    return mailbox or None


def get_folders(connection):
    """Return selectable mailbox names from an IMAP connection's LIST response."""
    typ, data = connection.list()
    if typ != "OK":
        print("Error listing folders")
        sys.exit(1)

    folders = []
    for entry in data or []:
        folder = parse_imap_list_entry(entry)
        if folder is not None:
            folders.append(folder)
    return folders


def migrate_emails(source_connection, destination_connection, folder):
    """Copy all messages in ``folder`` from source to destination IMAP connection."""
    mailbox = quote_mailbox(folder)
    try:
        source_connection.select(mailbox)
        typ, data = source_connection.search(None, "ALL")
        if typ != "OK":
            print(f"No messages found in {folder}")
            return

        for num in data[0].split():
            typ, msg_data = source_connection.fetch(num, "(RFC822)")
            if typ != "OK":
                print(f"Error fetching message {num} from {folder}")
                continue

            msg = msg_data[0][1]
            typ, _ = destination_connection.append(
                mailbox, "", imaplib.Time2Internaldate(None), msg
            )
            if typ != "OK":
                print(f"Error appending message {num} to {folder}")

    except Exception as e:
        print(f"Error in migrating emails from folder {folder}: {e}")
