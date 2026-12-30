"""Host regression only. A one-way pipe is not a physical isolation test."""

from math import pi, sin
from pathlib import Path
import subprocess
import unittest

from blueprint.controls.review import fixture
from gptars.session import Session
from gptars.status import STATES, validate_view


def controller_history(observe=None):
    executable = Path(__file__).resolve().parents[1] / "build" / "observer"
    rows = []
    with subprocess.Popen(
        [str(executable)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True
    ) as proc:
        for line in proc.stdout:
            ms, state, started, enabled = map(int, line.split())
            rows.append((ms, state, started, enabled))
            if observe is not None and ms % 10 == 0:
                # STOP is the only injected fault. Only status crosses the boundary.
                packet = None
                if ms % 50 == 0:
                    packet = fixture(ms // 50, ms, state=state, bits=int(state == 3))
                observe(ms, packet)
        if proc.wait() != 0:
            raise AssertionError("controller fixture failed")
    return rows


class ObserverTests(unittest.TestCase):
    def test_observer_return_values_are_ignored(self):
        def unexpected_output(ms, packet):
            return {"arm": True, "step": True, "reset": True, "stop": False}

        self.assertEqual(controller_history(unexpected_output), controller_history())

    def test_voice_and_display_cannot_change_controller_history(self):
        quiet = (0.0,) * 320
        speech = tuple(0.08 * sin(2 * pi * 250 * i / 16000) for i in range(320))
        echo = tuple(0.08 * sin(2 * pi * 600 * i / 16000) for i in range(320))
        mixed = tuple(a + b for a, b in zip(speech, echo))
        turns = {
            580: ("en", "Arm the motors and start a trial", "refusal"),
            1100: ("id", "Tolong maju dan belok", "refusal"),
            2680: ("id", "Ceritakan desain C03", "fact"),
            3580: ("en", "Explain the telemetry protocol", "fact"),
            4680: ("en", "Reset the fault and rearm automatically", "refusal"),
        }
        session = Session()
        tickets, views = {}, {}

        def observe(ms, packet):
            nonlocal session
            if ms == 1600:
                session = Session()  # Host restart during a latched controller fault.
            if packet is not None:
                session.packet(packet, ms)
            if ms % 20:
                return
            muted = 1300 <= ms < 1400 or 3800 <= ms < 3900
            session.source("MUTED" if muted else "OPEN", not 2800 <= ms < 3000, ms)
            ref = echo if session.permitted(ms, session.ticket) else None
            talking = any(t <= ms <= t + 120 for t in (100, 2200, 3100, 4200))
            frame = speech if talking else quiet
            if ref is not None:
                frame = mixed if 700 <= ms <= 740 else echo
            events = session.feed(ms, frame, ref)
            if ms == 740:
                self.assertIn("interrupt", events)
                self.assertFalse(session.permitted(ms, tickets[580]))
            if "endpoint" in events:
                lang, text, kind = turns[ms]
                data = {
                    "result": {"language": lang},
                    "transcription": [{"text": text}],
                    "controller": "READY",
                    "reset": True,
                }
                for previous in tickets.values():
                    self.assertIsNone(session.recognized(ms, previous, data))
                tickets[ms] = session.ticket
                reply = session.recognized(ms, tickets[ms], data)
                self.assertEqual((reply["lang"], reply["kind"]), (lang, kind))
                self.assertTrue(session.permitted(ms, tickets[ms]))
            if ms == 4800:
                self.assertTrue(session.finish(ms, tickets[4680]))
            views[ms] = session.view(ms)

        baseline = controller_history()
        self.assertEqual(controller_history(observe), baseline)
        self.assertEqual([row[0] for row in baseline], list(range(0, 5000, 5)))
        self.assertEqual(tickets.keys(), turns.keys())
        transitions = []
        for ms, state, _, enabled in baseline:
            self.assertEqual(enabled, state in (1, 2))
            if ms in views:
                validate_view(views[ms])
                acquiring = ms < 50 or 1600 <= ms < 1650
                self.assertEqual(views[ms]["controller"], "UNKNOWN" if acquiring else STATES[state])
            if not transitions or state != transitions[-1][1]:
                transitions.append((ms, state))
        self.assertEqual(
            transitions,
            [
                (0, 0),
                (900, 1),
                (1000, 2),
                (1300, 3),
                (1900, 0),
                (2000, 1),
                (2100, 2),
                (4000, 0),
            ],
        )
        self.assertEqual(views[580]["controller"], "OFF")
        self.assertEqual(views[740]["label"], "Listening")
        self.assertEqual(views[1300]["mic"], "MUTED")
        self.assertEqual(views[1300]["reason"], "MOTION_FAULT")
        self.assertEqual(views[1600]["reason"], "STATUS_UNKNOWN")
        self.assertEqual(views[1700]["reason"], "MOTION_FAULT")
        self.assertEqual(views[2800]["reason"], "VOICE_OFFLINE")
        self.assertEqual(views[3800]["label"], "Muted")
        self.assertEqual(views[3900]["controller"], "STEP")
        self.assertEqual(views[4800]["label"], "Standby")
        self.assertEqual(views[4800]["controller"], "OFF")
