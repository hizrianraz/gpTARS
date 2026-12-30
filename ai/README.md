# Offline conversation on MK1

From the repository root, run `make chat` for typed questions or `make session` for a repeatable walkthrough. Both paths use the same turn detector, assistant, telemetry receiver and output checks. Time, microphone feedback, audio frames and controller packets come from a [desktop fixture](../gptars/demo.py). No devices or inference services are needed.

## Ask the guide

Begin each question with `en` or `id`. This supplies the language a recognizer would normally report. Try `id Jawab dalam bahasa Inggris: Berapa resolusi layar?` for a reply in English. The guide answers from 19 [project topics](../gptars/dialogue.py) and can ask for clarification. It cannot verify current physical conditions, issue commands or change observations.

Memory starts off. Use `en memory on` or `id aktifkan memori` to remember one topic code in the session. Ask `en more` or `id jelaskan lagi` for a second fact. Clear it with `en forget` or `id lupakan`. Mute, loss of required feedback and controller faults also clear memory. The program does not save a transcript. Typed input and replies can remain in terminal scrollback.

## Replay Console 03

Run `python3 -B -m gptars --trace` for one JSON object per transition. Each record includes the scenario, simulated milliseconds, event, cancellation flag and a validated seven-field `view`. The view contains only version, controller state, microphone state, status age, fault bits, label and reason. A Stopped label means the assistant is unavailable. It cannot confirm physical standstill.

The [session](../gptars/session.py) has a single owner. Keep advancing its monotonic clock with `view(ms)` while any worker is busy. Supply trusted observations independently of user input.

1. Use `packet(data, ms)` for one 24-byte v1 status frame, or add `fragment=True` for split reads. A valid pair of sequential frames establishes status. Corruption, gaps and an age of 250 ms invalidate it. Discard queued transport data before calling `drained(ms)` and acquiring a fresh pair. CRC checks integrity only.
2. Supply known microphone and worker feedback with `source(mic, worker, ms)`. Feedback expires at 120 ms. Feed 320 normalized mono samples every 20 ms at 16 kHz with `feed(ms, frame, reference)`. Supply the corresponding playback reference during output. Three consecutive loud residual frames start a turn, including across a playback boundary. The simple echo estimate is for synthetic tests.
3. At the endpoint, retain the current ticket and hand off an in-memory whisper.cpp result. Use `recognized` for immediate deterministic answers or `submit` and nonblocking `collect` for a worker. A new utterance retires the old ticket. Late results cannot authorize playback or commit a pending memory change.
4. Check `permitted(ms, ticket)` immediately before each output block. Stop on refusal. Call `finish(ms, ticket)` after the final block. Waiting and playback have respective deadlines of four and eight seconds.

The [observer test](../tests/test_observer.py) compares every tick of a synthetic C++ interlock run with and without the host processing its output. The observer has no return channel. This test does not measure physical timing.

## Repeat the longer checks

Run `make soak` to repeat the [four stress tests](../tests/soak.py) included in `make test`. Two runs each advance 30 minutes of virtual time through 60 alternating English and Indonesian cues. The first checks steady playback. The second rotates mute, controller faults, missing packets, interruptions and worker loss across both languages. It expects 50 cancellations, 10 replacement turns and no stale output. Every idle audio frame still passes through the gate.

The remaining checks exercise 20,000 packets with repeatable fragmentation and every pair of topic IDs against a mock service. No performance estimates or model scores come from these tests.

## Optional topic selection

`python3 -B -m gptars --chat --local-selector` explicitly enables a tie-breaker on `127.0.0.1:8081`. It requires a trusted local chat completions service with model alias `gptars` and grammar support. Only ambiguous matches with two to four topics qualify. The request carries public topic IDs, labels and matched vocabulary. Those terms can reveal interests, so keep the endpoint local and disable server logging. The full question, history and telemetry stay out of the request.

Only a listed ID can select a curated reply. A failure, invalid answer or missed 200 ms budget disables further selection for that session. The guide asks for clarification. This budget is a host setting and has yet to be measured on a Pi. See [paired model evaluation](../docs/model-review.md) for comparing offline runs.

## Separate one-turn voice client

Run `python3 ai/test_voice.py` for a mocked request with no microphone, model, network or robot. The optional client handles one turn and exits. It exposes no function calls or motor controls.

### Text

Provide your own compatible inference server on loopback port 8081 with model alias `gptars` and endpoint `/v1/chat/completions`. It must accept chat messages with text content parts and return an assistant message. No model or server is bundled.

```sh
python3 ai/voice.py --text "Describe a fixed sole in one sentence."
python3 ai/voice.py --language id --text "Apa itu pusat massa?"
```

### Optional audio and camera

- On Linux, recording uses arecord and whisper-cli. Point TARS_STT to a local speech recognition model. Use `--record 4` in place of the text input to explicitly record four seconds.
- For `--speak`, provide piper, aplay and a local voice model path in TARS_VOICE_EN or TARS_VOICE_ID. The input and output devices default to ALSA default. Override with TARS_IN or TARS_OUT.
- The optional `--studio` flag uses port 8082 instead. If forwarded elsewhere, prompts leave this device. With `--studio --see`, rpicam-still captures a single image and sends it to that service. Only use a trusted service and capture with consent.

The client disables HTTP redirects and environment proxies. Audio and images use a temporary directory. The inference server and external tools may keep their own logs. Test offline behavior with the network disconnected. Actual Pi latency, temperature and recognition quality have yet to be measured.
