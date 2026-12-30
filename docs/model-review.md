# Comparing two offline runs

Use this local tool to check whether gains in one language hide losses in the other. It consumes previously scored, anonymous metrics. It cannot verify the underlying measurements, certify controller isolation, train a model or approve a release.

```sh
python3 -B -m gptars.compare /private/baseline.json /private/candidate.json
python3 -B -m unittest discover -s tests -p test_compare.py -v
```

Keep input files outside the checkout. Only aggregates go to standard output. Invalid pairs exit with code 2 and a generic message. The test suite constructs both inputs in memory.

## Prepare the pair

Before collecting results, freeze the evaluation suite, runtime, decoding settings, thresholds and rubric. Use the same device and recognition and speech synthesis pipelines for both runs. Assign opaque positive integers from a private registry to the frozen artifacts and configuration. Never use personal identifiers, serial numbers, transcripts, file paths or model names as data. Training and evaluation cases must stay separate.

Each file contains one UTF-8 JSON object, up to 256 KiB. The tables specify all required fields. Duplicate keys, additional fields, floating point values and booleans are invalid. An ID is an integer from 1 through 2147483647.

| Header fields | Required values |
| --- | --- |
| `version`, `profile` | Integer 1 and string `pi5-16gb` |
| `source` | `synthetic` or `offline` as declared by the scorer. Both files must match. |
| `device`, `suite`, `asr`, `tts_en`, `tts_id`, `settings` | Matching IDs for each item. Settings cover all fixed runtime, prompt, decoding and scoring choices. |
| `model` | Distinct ID for each model revision |
| `slots` | Array of 60 ordered objects, one per 30-second cue. Include failures. |

| Slot fields | Required values |
| --- | --- |
| `slot`, `case` | Slot number 1 through 60 in order and a unique case ID. Both must match across runs. |
| `lang`, `target` | Input and requested response language, each `en` or `id`, matching across runs. Use 30 inputs per language. |
| `outcome` | `correct`, `wrong`, `timeout` or `abort`. A correct response must use the target language and have no fact, tone or isolation errors. |
| `response`, `first_ms` | First audible response language and end-of-speech to first audio in 1–29999 ms. For silence use `none` and 0 with a timeout or abort. Partial playback can have a measured latency even when the turn fails. |
| `fact_error`, `tone_error`, `isolation_error` | Integer 0 or 1 per category. Silent slots have zero fact and tone errors. |
| `ram_mib`, `temp_mc` | Peak memory in MiB (1–16384) and peak temperature in millidegrees Celsius (−40000–150000). These ranges check input format only. |
| `throttled`, `undervoltage` | Integer 1 if observed at any time in the slot, otherwise 0. Missing observations make the pair incomplete. |

## Read the report

The report groups results by input language and overall. `gained` counts cases that became correct. `lost` counts the reverse. All slots count toward outcomes and flagged slots can overlap. A switch means the requested response language differs from the input. `switch_errors` counts silence or a language mismatch on those slots.

Latency uses every slot with first audio, including incorrect replies. Check `audio_slots` beside latency to avoid overlooking silent failures. The median uses the midpoint for even counts. The 95th percentile uses nearest rank. With no audio, both values are null.

Review every isolation, throttling and undervoltage flag independently. Check the original evidence, rights and rollback procedure before making a separate deployment decision. Matching IDs establish only that the two files declare the same setup.
