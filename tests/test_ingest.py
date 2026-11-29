import io
import sqlite3

from src.retention.ingest import SCHEMA, guest_rows, hash_id, payment_rows

KEY = b"test-salt"


def test_phone_hash_ignores_formatting_and_country_code():
    assert hash_id("(604) 555-0100", KEY, "phone") == hash_id("+1 604 555 0100", KEY, "phone")
    assert hash_id("", KEY, "phone") is None
    assert hash_id("604", KEY, "phone") != hash_id("604", b"other", "phone")


def test_payment_rows_drop_card_details():
    csv_text = ("Location,Payment Id,Order Date,Dining Option,Amount,Type,Card Type,Last 4 Card Digits\n"
                "Port Moody,11,2025-01-01 18:20,Doordash - Delivery,\"$1,097.50\",Other,VISA,4242\n")
    (row,) = payment_rows(io.StringIO(csv_text))
    assert row == ("11", "2025-01-01 18:20", "2025-01-01", "Doordash - Delivery", "doordash", 1097.5, "Other")
    assert "4242" not in row and "VISA" not in row


def test_guest_rows_keep_no_names_phones_or_emails():
    csv_text = ("email1,email1MarketingPreference,phone1,firstName,lastName,firstVisitDate,lastVisitDate,"
                "lastDiningBehavior,totalVisits,diningBehaviors,averageSpend,averageTip,averageTipPercentage,"
                "lifetimeSpend,guestGuid\n"
                "a@b.com,SUBSCRIBED,6045550100,Ann,Lee,2024-05-07T02:00:00.000,2024-06-01T20:00:00.000,"
                "TAKE_OUT,2,TAKE_OUT,40.0,4.0,0.1,80.0,g-1\n")
    (row,) = guest_rows(io.StringIO(csv_text), KEY)
    flat = " ".join(map(str, row))
    for pii in ("a@b.com", "6045550100", "Ann", "Lee"):
        assert pii not in flat
    assert row[0] == "g-1" and row[5] == "SUBSCRIBED"
    assert row[6] == "2024-05-06"  # 02:00 UTC is the previous evening in Vancouver
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO guests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", row)
