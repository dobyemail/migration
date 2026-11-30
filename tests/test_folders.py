import pytest

from imap_utils import get_folders, parse_imap_list_entry, quote_mailbox


class _DummyIMAP:
    def __init__(self, status, entries):
        self._status = status
        self._entries = entries

    def list(self):
        return self._status, self._entries


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (b'(\\HasNoChildren) "/" "INBOX"', "INBOX"),
        (b'(\\HasNoChildren) "." "INBOX"', "INBOX"),
        (b'(\\HasNoChildren) "." INBOX', "INBOX"),
        (b'(\\HasNoChildren \\Sent) "." "INBOX.Sent Items"', "INBOX.Sent Items"),
        (b'(\\HasNoChildren) NIL Archive', "Archive"),
        (b'(\\HasNoChildren) "/" "Team \\"Alpha\\""', 'Team "Alpha"'),
        ((b'(\\HasNoChildren) "." {12}', b"Folder Name!"), "Folder Name!"),
        (b")", None),
        (b'(\\Noselect \\HasChildren) "." "INBOX"', None),
        ((b'(\\Noselect) "." {6}', b"Nested"), None),
        (b'(\\HasNoChildren) "/" ""', None),
        (b"malformed line without flags", None),
        (None, None),
    ],
)
def test_parse_imap_list_entry(raw, expected):
    assert parse_imap_list_entry(raw) == expected


def test_get_folders_dovecot_mixed_entries():
    conn = _DummyIMAP(
        "OK",
        [
            b'(\\HasNoChildren) "." INBOX',
            b'(\\HasNoChildren \\Sent) "." "INBOX.Sent Items"',
            b'(\\HasChildren) "." "INBOX.Projects/2026"',
            b'(\\Noselect \\HasChildren) "." "Public"',
            (b'(\\HasNoChildren) "." {11}', b"Notes & Log"),
            b")",
            b'(\\HasNoChildren) NIL Drafts',
        ],
    )
    assert get_folders(conn) == [
        "INBOX",
        "INBOX.Sent Items",
        "INBOX.Projects/2026",
        "Notes & Log",
        "Drafts",
    ]


def test_get_folders_exits_on_non_ok_status():
    conn = _DummyIMAP("NO", [])
    with pytest.raises(SystemExit) as exc:
        get_folders(conn)
    assert exc.value.code == 1


def test_quote_mailbox():
    assert quote_mailbox("INBOX") == "INBOX"
    assert quote_mailbox("Sent Items") == '"Sent Items"'
    assert quote_mailbox('Team "Alpha"') == '"Team \\"Alpha\\""'
    assert quote_mailbox("") == '""'
