import tempfile
import unittest
from pathlib import Path
from datetime import date
from decimal import Decimal
from migration.cdc import read_events, replay


class CdcTests(unittest.TestCase):
    def test_insert_update_delete_and_retry(self):
        events = read_events("data/cdc_events.csv", 0, 5)
        state = replay({}, events)
        self.assertEqual(state[("DEMO", date(2025, 1, 2))], (3, False, Decimal("101"), 1050))
        self.assertTrue(state[("DEMO", date(2025, 1, 3))][1])
        self.assertEqual(sum(not row[1] for row in state.values()), 2)
        self.assertEqual(replay(state, events), state)
        self.assertEqual(replay(state, events[:2]), state)

    def test_missing_offset_and_invalid_window(self):
        for lower, upper in ((0, 6), (1, 5), (5, 5), (-1, 5)):
            with self.assertRaises(ValueError):
                read_events("data/cdc_events.csv", lower, upper)

    def test_bad_event(self):
        header = "event_id,op,symbol,trade_date,close,volume\n"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "feed.csv"
            for row in ("1,I,DEMO,2025-01-02,NaN,1", "1,D,DEMO,2025-01-02,1,1", "1,I,DEMO,2025-01-02,1,-1", "2,I,DEMO,2025-01-02,1,1", "1,I,../x,2025-01-02,1,1"):
                p.write_text(header + row + "\n")
                with self.assertRaises(ValueError):
                    read_events(p, 0, 1)
