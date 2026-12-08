"""Identical assertions can run under pytest or stdlib unittest."""
import unittest

from lab.contract import run_contracts


class ContractTests(unittest.TestCase):
    def test_all_states_and_break_then_fix(self):
        events = run_contracts()
        self.assertEqual(len(events), 10)
        self.assertEqual(sum(event["observed"] == 502 for event in events), 2)
