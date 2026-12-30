"""Optional longer host regressions. Virtual time cannot measure Pi performance."""

from collections import Counter
from itertools import combinations
import json
from random import Random
import unittest
from unittest.mock import patch

from gptars.demo import Demo, recognition, status_packet
from gptars.dialogue import TOPICS
from gptars.selector import local_topic
from gptars.status import Receiver, SIZE, validate_view


class Soak(unittest.TestCase):
    def run_session(self, disrupted):
        """Exercise the full 30-second intervals, including all the idle frames."""
        events = Counter()
        retired = []

        def observe(row):
            validate_view(row["view"])
            if row["cancelled"]:
                events[row["event"]] += 1

        demo = Demo(observe=observe)
        session, start = demo.session, demo.ms
        for slot in range(60):
            with self.subTest(slot=slot + 1):
                lang, question = (("en", "Describe the screen"), ("id", "Jelaskan konsol"))[slot % 2]
                ticket = demo.utter()
                # A delayed completion must not consume a newer live ticket.
                for old in retired:
                    self.assertIsNone(session.recognized(demo.ms, old, recognition(lang, "memory on")))
                retired.append(ticket)
                reply = demo.answer(ticket, lang, question)
                self.assertEqual(
                    (reply["lang"], reply["sources"], reply["memory"]), (lang, ["DISPLAY"], False)
                )
                for old in retired[:-1]:
                    self.assertFalse(session.permitted(demo.ms, old))
                    self.assertFalse(session.finish(demo.ms, old))

                # Rotate the injection so each condition covers both languages.
                case = (slot + slot // 6) % 6 if disrupted else 0
                if case == 0:
                    demo.play(ticket)
                elif case == 1:
                    self.assertEqual(demo.advance(1, mute=True, output=ticket), 0)
                elif case == 2:
                    demo.advance(4, fault=True, output=ticket)
                elif case == 3:
                    demo.advance(14, stream=False, output=ticket)
                    self.assertEqual(session.view(demo.ms)["controller"], "UNKNOWN")
                    session.drained(demo.ms)
                elif case == 4:
                    self.assertEqual(demo.advance(3, speech=True, output=ticket), 2)
                    demo.advance(18)
                    replacement = session.ticket
                    self.assertIsNot(replacement, ticket)
                    self.assertEqual(demo.answer(replacement, lang, question)["lang"], lang)
                    demo.play(replacement)
                    retired.append(replacement)
                else:
                    session.source("OPEN", False, demo.ms)
                    demo.report()

                self.assertFalse(session.permitted(demo.ms, ticket))
                self.assertIsNone(session.ticket)
                next_ms = start + (slot + 1) * 30000
                demo.advance((next_ms - demo.ms) // 20)
                self.assertEqual(demo.ms, next_ms)
                self.assertEqual(session.view(demo.ms)["label"], "Standby")
        expected = dict.fromkeys(
            ("hard_mute", "motion_fault", "status_unknown", "interrupt", "voice_offline"), 10
        )
        self.assertEqual(events, expected if disrupted else {})
        self.assertEqual(session.cancellations, 50 if disrupted else 0)
        self.assertEqual(len(retired), 70 if disrupted else 60)

    def test_60_steady_turns(self):
        self.run_session(False)

    def test_60_turns_with_50_cancellations_and_10_replacements(self):
        self.run_session(True)

    def test_20000_fragmented_packets(self):
        rng = Random(20261230)
        rx = Receiver()
        for i in range(20000):
            ms = 50 * i
            fault = i % 201 == 200
            packet = status_packet(ms, fault)
            cuts = [0] + sorted(rng.sample(range(1, SIZE), rng.randrange(6))) + [SIZE]
            for left, right in zip(cuts, cuts[1:]):
                self.assertEqual(rx.feed_chunk(packet[left:right], ms), i > 0 and right == SIZE)
            view = rx.view(ms, "OPEN", 0, True)
            validate_view(view)
            self.assertEqual(view["controller"], "UNKNOWN" if not i else "FAULT" if fault else "OFF")

    def test_all_topic_pairs_with_mock_selector(self):
        with patch("gptars.selector.HTTPConnection") as http:
            response = http.return_value.getresponse.return_value
            response.status = 200
            for a, b in combinations(TOPICS, 2):
                menu = tuple((k, TOPICS[k][0], tuple(TOPICS[k][1].split("|"))) for k in (a, b))
                choice = {"finish_reason": "stop", "message": {"role": "assistant", "content": b}}
                response.read.return_value = json.dumps({"choices": [choice]}).encode()
                self.assertEqual(local_topic(menu), b)
                request = json.loads(http.return_value.request.call_args.args[2])
                self.assertEqual(request["grammar"], f'root ::= "{a}" | "{b}"')
