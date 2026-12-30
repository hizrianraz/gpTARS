"""Optional, bounded topic selection through an existing local inference service."""

from http.client import HTTPConnection
import json

from .dialogue import TOPICS


def local_topic(menu):
    """Resolve ties using only public labels and allowlisted vocabulary.

    No conversation text, observation, history or secrets enter this request.
    An unrecognized result is discarded. The caller supplies the wall deadline.
    """
    if type(menu) is not tuple or not 2 <= len(menu) <= 4:
        raise ValueError("Expected a short menu")
    ids = []
    for entry in menu:
        if type(entry) is not tuple or len(entry) != 3:
            raise ValueError("Unexpected menu entry")
        key, label, hits = entry
        if type(key) is not str or key not in TOPICS or key in ids or type(label) is not str:
            raise ValueError("Unexpected topic")
        title, aliases = TOPICS[key][:2]
        terms = aliases.split("|")
        if (
            label != title
            or type(hits) is not tuple
            or not 1 <= len(hits) <= len(terms)
            or any(type(hit) is not str or hit not in terms for hit in hits)
            or len(set(hits)) != len(hits)
        ):
            raise ValueError("Unexpected candidate")
        ids.append(key)
    request = {
        "model": "gptars",
        "messages": [
            {"role": "system", "content": "Select the most specific topic. Return only its ID."},
            {"role": "user", "content": json.dumps(menu)},
        ],
        "grammar": "root ::= " + " | ".join(json.dumps(key) for key in ids),
        "temperature": 0,
        "max_tokens": 12,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    # Fixed numeric loopback address. No redirects, proxies, alternate hosts or fallback.
    conn = HTTPConnection("127.0.0.1", 8081, timeout=1.0)
    try:
        conn.request(
            "POST", "/v1/chat/completions", json.dumps(request), {"Content-Type": "application/json"}
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Local selector unavailable")
        body = response.read(16385)
        if len(body) > 16384:
            raise ValueError("Selector response too large")
        (choice,) = json.loads(body)["choices"]
        message = choice["message"]
        if (
            choice.get("finish_reason") != "stop"
            or message.get("role") != "assistant"
            or message.get("tool_calls")
            or message.get("function_call")
            or message.get("content") not in ids
        ):
            raise ValueError("Invalid selection")
        return message["content"]
    finally:
        conn.close()
