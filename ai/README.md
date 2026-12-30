# Local conversation experiment

Run `python3 ai/test_voice.py` for a mocked request with no microphone, model, network or robot. The optional client handles one turn and exits. It exposes no function calls or motor controls.

## Text

Provide your own compatible inference server on loopback port 8081 with model alias `gptars` and endpoint `/v1/chat/completions`. It must accept chat messages with text content parts and return an assistant message. No model or server is bundled.

```sh
python3 ai/voice.py --text "Describe a fixed sole in one sentence."
python3 ai/voice.py --language id --text "Apa itu pusat massa?"
```

## Optional audio and camera

- On Linux, recording uses arecord and whisper-cli. Point TARS_STT to a local speech recognition model. Use `--record 4` in place of the text input to explicitly record four seconds.
- For `--speak`, provide piper, aplay and a local voice model path in TARS_VOICE_EN or TARS_VOICE_ID. The input and output devices default to ALSA default. Override with TARS_IN or TARS_OUT.
- The optional `--studio` flag uses port 8082 instead. If forwarded elsewhere, prompts leave this device. With `--studio --see`, rpicam-still captures a single image and sends it to that service. Only use a trusted service and capture with consent.

The client disables HTTP redirects and environment proxies. Audio and images use a temporary directory. The inference server and external tools may keep their own logs. Test offline behavior with the network disconnected. Actual Pi latency, temperature and recognition quality have yet to be measured.
