"""Synthetic, deterministic sessions. No capture, playback or model service."""

import random
import unittest

from blueprint.controls.review import fixture
from gptars.session import Session


SILENCE = (0,) * 320
BURST = (0.08, -0.08) * 160
ECHO = tuple(random.Random(426).choices((-0.2, 0.2), k=320))


def result(text="What is the UART protocol?", language="en"):
    return {"result": {"language": language}, "transcription": [{"text": text}]}


class Bench:
    """One owner clock. Every third 20 ms block gets a status update."""

    def __init__(self):
        self.s = Session()
        self.ms = 60
        self.s.packet(fixture(0, 0), 0)
        self.s.packet(fixture(1, 60), 60)
        self.s.source("OPEN", True, 60)

    def blocks(self, count, frame=SILENCE, ref=None, *, status=True, feedback=True):
        for _ in range(count):
            self.ms += 20
            if status and self.ms % 60 == 0:
                self.s.packet(fixture(self.ms // 60, self.ms), self.ms)
            if feedback:
                self.s.source("OPEN", True, self.ms)
            events = self.s.feed(self.ms, frame, ref)
        return events

    def request(self):
        self.blocks(3, BURST)
        self.blocks(18)
        return self.s.ticket

    def speaking(self):
        token = self.request()
        if not self.s.recognized(self.ms, token, result()):
            raise AssertionError("Synthetic turn did not reach playback")
        return token


class SessionTests(unittest.TestCase):
    def test_bilingual_turns_and_single_use(self):
        b = Bench()
        for text, lang, topic in (
            ("Describe the UART", "en", "STATUS"),
            ("Bagaimana desain telapak?", "id", "SOLES"),
        ):
            self.assertEqual(b.s.view(b.ms)["label"], "Standby")
            self.assertEqual(b.blocks(3, BURST), ["start"])
            self.assertEqual(b.s.view(b.ms)["label"], "Listening")
            self.assertEqual(b.blocks(18), ["endpoint"])
            ticket = b.s.ticket
            self.assertEqual(b.s.view(b.ms)["label"], "Thinking")
            reply = b.s.recognized(b.ms, ticket, result(text, lang))
            self.assertEqual((reply["lang"], reply["sources"]), (lang, [topic]))
            self.assertIsNone(b.s.recognized(b.ms, ticket, result("memory on")))
            self.assertEqual(b.s.view(b.ms)["label"], "Speaking")
            self.assertTrue(b.s.permitted(b.ms, ticket))
            self.assertTrue(b.s.finish(b.ms, ticket))
            self.assertFalse(b.s.finish(b.ms, ticket))
        self.assertEqual(b.s.cancellations, 0)

    def test_host_restart_and_foreign_ticket(self):
        old = Bench().request()
        b = Bench()
        active = b.request()
        self.assertIsNone(b.s.recognized(b.ms, old, result("memory on")))
        self.assertFalse(b.s.recognized(b.ms, active, result())["memory"])
        self.assertFalse(b.s.finish(b.ms, old))
        self.assertTrue(b.s.permitted(b.ms, active))

    def test_aligned_echo_and_interruption(self):
        b = Bench()
        old = b.speaking()
        for delay in range(-16, 17):
            echo = tuple(-0.7 * x for x in ECHO[delay:] + ECHO[:delay])
            self.assertEqual(b.blocks(3, echo, ECHO), [])
            self.assertTrue(b.s.permitted(b.ms, old))
        mixed = tuple(x + y for x, y in zip(echo, BURST))
        self.assertEqual(b.blocks(2, mixed, ECHO), [])
        self.assertTrue(b.s.permitted(b.ms, old))
        self.assertEqual(b.blocks(1, mixed, ECHO), ["interrupt", "start"])
        self.assertFalse(b.s.permitted(b.ms, old))
        self.assertEqual(b.blocks(18), ["endpoint"])
        self.assertIsNone(b.s.recognized(b.ms, old, result()))
        self.assertIsNotNone(b.s.recognized(b.ms, b.s.ticket, result()))

    def test_new_speech_cancels_pending_result(self):
        b = Bench()
        old = b.request()
        self.assertEqual(b.blocks(3, BURST), ["cancel", "start"])
        b.blocks(18)
        self.assertIsNone(b.s.recognized(b.ms, old, result("memory on")))
        self.assertFalse(b.s.recognized(b.ms, b.s.ticket, result())["memory"])

    def test_lost_reference(self):
        b = Bench()
        token = b.speaking()
        self.assertIn("reference_missing", b.blocks(1))
        self.assertFalse(b.s.permitted(b.ms, token))
        self.assertEqual(b.s.cancellations, 1)

    def test_mute_worker_and_feedback_loss(self):
        for mic, ready, reason in (
            ("MUTED", True, "HARD_MUTE"),
            (None, True, "MIC_UNKNOWN"),
            ("OPEN", False, "VOICE_OFFLINE"),
        ):
            b = Bench()
            ticket = b.request()
            self.assertTrue(b.s.recognized(b.ms, ticket, result("memory on"))["memory"])
            b.s.source(mic, ready, b.ms)
            self.assertEqual(b.s.view(b.ms)["reason"], reason)
            b.s.source("OPEN", True, b.ms)
            self.assertFalse(b.s.permitted(b.ms, ticket))
            fresh = b.request()
            self.assertFalse(b.s.recognized(b.ms, fresh, result())["memory"])

    def test_expiry_edges_while_other_observations_continue(self):
        for steps, source, reason in ((5, "feedback", "MIC_UNKNOWN"), (12, "status", "STATUS_UNKNOWN")):
            b = Bench()
            token = b.speaking()
            last = b.ms + (120 if source == "feedback" else 250)
            b.blocks(steps, ref=SILENCE, **{source: False})
            self.assertTrue(b.s.permitted(last - 1, token))
            self.assertFalse(b.s.permitted(last, token))
            self.assertEqual(b.s.view(last)["reason"], reason)

    def test_transport_loss_latches_until_drain_and_reacquisition(self):
        original = fixture(9, 540)
        for bad in (fixture(8, 480), fixture(9, 540, boot=4), original[:-1] + bytes([original[-1] ^ 1])):
            b = Bench()
            token = b.speaking()
            self.assertFalse(b.s.packet(bad, 500))
            self.assertFalse(b.s.permitted(500, token))
            self.assertFalse(b.s.packet(original, 540))
            b.s.drained(540)
            self.assertFalse(b.s.packet(fixture(10, 600), 600))
            self.assertEqual(b.s.view(600)["reason"], "STATUS_UNKNOWN")
            wire = fixture(11, 660)
            self.assertFalse(b.s.packet(wire[:9], 655, fragment=True))
            self.assertTrue(b.s.packet(wire[9:], 660, fragment=True))
            b.s.source("OPEN", True, 660)
            self.assertEqual(b.s.view(660)["label"], "Standby")
            self.assertFalse(b.s.permitted(660, token))

    def test_fault_during_playback_outranks_mute(self):
        b = Bench()
        token = b.speaking()
        b.s.packet(fixture(9, 540, state=3, bits=1), 520)
        b.s.source("MUTED", True, 520)
        self.assertEqual(b.s.view(520)["reason"], "MOTION_FAULT")
        self.assertEqual(b.s.last_cancel, "motion_fault")
        self.assertFalse(b.s.permitted(520, token))

    def test_invalid_inputs(self):
        for malformed in (None, (0,) * 321, (float("nan"),) * 320, (False,) * 320, (1.1,) * 320):
            b = Bench()
            token = b.speaking()
            self.assertEqual(b.blocks(1, malformed, SILENCE), ["audio_fault"])
            self.assertFalse(b.s.permitted(b.ms, token))
        b = Bench()
        token = b.request()
        self.assertIsNone(b.s.recognized(b.ms, token, result(language="invalid")))
        self.assertIsNone(b.s.recognized(b.ms, token, result()))
        self.assertEqual(b.s.last_cancel, "invalid_result")

    def test_frame_spacing_and_clock_rollback(self):
        for delta in (0, 14, 15, 59, 60):
            b = Bench()
            token = b.speaking()
            b.s.feed(b.ms + delta, SILENCE, SILENCE)
            self.assertEqual(b.s.permitted(b.ms + delta, token), 15 <= delta < 60)
        b = Bench()
        token = b.speaking()
        with self.assertRaises(ValueError):
            b.s.view(b.ms - 1)
        self.assertEqual(b.s.last_cancel, "clock_fault")
        self.assertFalse(b.s.permitted(b.ms, token))

    def test_duration_limits(self):
        b = Bench()
        self.assertEqual(b.blocks(300, BURST), ["utterance_timeout"])
        self.assertIsNone(b.s.ticket)
        for length, reason in ((4000, "worker_timeout"), (8000, "playback_timeout")):
            b = Bench()
            token = b.request() if length == 4000 else b.speaking()
            deadline = b.ms + length
            b.blocks(length // 20 - 1, ref=SILENCE)
            b.s.view(deadline - 1)
            self.assertIs(b.s.ticket, token)
            b.s.view(deadline)
            self.assertEqual(b.s.last_cancel, reason)
            self.assertFalse(b.s.permitted(deadline, token))
            self.assertIsNone(b.s.recognized(deadline, token, result()))
