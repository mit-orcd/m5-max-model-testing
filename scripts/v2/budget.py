"""Separate grading from generation cost. Limits are per request."""

import time
import json
import httpx

SOFT = 4096
EXTENDED = 16384
HARD = 32768


def band(tokens):
    if tokens is None:
        return "unknown"
    if tokens > EXTENDED:
        return "above 16K"
    if tokens > SOFT:
        return "over 4K"
    return "within 4K"


def request_limit(client, base, messages, ceiling, context):
    if not 1 <= ceiling <= HARD:
        raise ValueError("Invalid generation ceiling")
    if not context:
        return ceiling

    def post(path, params):
        response = client.post(base.removesuffix("/v1") + path, json=params)
        response.raise_for_status()
        return response.json()

    rendered = post("/apply-template", {"messages": messages})["prompt"]
    count = len(
        post("/tokenize", dict(content=rendered, add_special=True, parse_special=True))[
            "tokens"
        ]
    )
    available = context - count - 8
    if available <= 0:
        raise ValueError("Prompt exceeds the context window")
    return min(ceiling, available)


def stream_response(client, base, params, timeout):
    """Keep partial text at the deadline. Never persist the reasoning trace."""
    start = time.monotonic()
    text = []
    thinking = []
    usage = {}
    finish = None
    timed_out = False
    visible = checked = 0
    with client.stream(
        "POST",
        base + "/chat/completions",
        json=dict(params, stream=True, stream_options={"include_usage": True}),
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if chunk.get("model") and chunk["model"] != params["model"]:
                raise ValueError("Unexpected served model")
            if chunk.get("usage"):
                usage = chunk["usage"]
            for choice in chunk.get("choices", []):
                delta = choice.get("delta", {})
                text.append(delta.get("content") or "")
                visible += len(text[-1])
                thinking.append(delta.get("reasoning_content") or "")
                finish = choice.get("finish_reason") or finish
            if not finish and visible - checked >= 128:
                checked = visible
                if repetition("".join(text)):
                    finish = "repetition"
                    usage = {}
                    break
            if not finish and time.monotonic() - start >= timeout:
                finish = "length"
                timed_out = True
                break
    if not finish:
        raise ValueError("Stream ended without finish metadata")
    return dict(
        usage=usage,
        deadline=timed_out,
        choices=[
            dict(
                finish_reason=finish,
                message=dict(
                    content="".join(text), reasoning_content="".join(thinking)
                ),
            )
        ],
    )


def count_text(client, base, text):
    if not text:
        return 0
    try:
        resp = client.post(
            base.removesuffix("/v1") + "/tokenize",
            json=dict(content=text, add_special=False, parse_special=False),
        )
        resp.raise_for_status()
        return len(resp.json()["tokens"])
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return None


def generate(
    client,
    base,
    model,
    prompts,
    ceiling=HARD,
    context=None,
    temperature=0,
    seed=42,
    timeout=1200,
):
    base = base.rstrip("/")
    answers = []
    usage = []
    finish = []
    elapsed = 0
    for prompt in prompts:
        messages = [dict(role="user", content=prompt)]
        limit = request_limit(client, base, messages, ceiling, context)
        start = time.monotonic()
        params = dict(
            model=model,
            messages=messages,
            temperature=temperature,
            seed=seed,
            max_tokens=limit,
        )
        if context:
            payload = stream_response(client, base, params, timeout)
        else:
            response = client.post(base + "/chat/completions", json=params)
            response.raise_for_status()
            payload = response.json()
        elapsed += time.monotonic() - start
        if payload.get("model") and payload["model"] != model:
            raise ValueError("Unexpected served model")
        pick = payload["choices"][0]
        msg = pick["message"]
        info = payload.get("usage") or {}
        if pick.get("finish_reason") not in ("stop", "length", "repetition"):
            raise ValueError("Incomplete server response")
        total = info.get("completion_tokens")
        reason = (info.get("completion_tokens_details") or {}).get("reasoning_tokens")
        chars = len(msg.get("reasoning_content") or "")
        if type(total) is not int or total < 0:
            total = None
        if type(reason) is not int or total is None or not 0 <= reason <= total:
            reason = None
        answer = total - reason if reason is not None else None
        method = "server" if reason is not None else "unknown"
        if context and reason is None:
            answer = count_text(client, base, msg.get("content") or "")
            reason = count_text(client, base, msg.get("reasoning_content") or "")
            method = "tokenized visible fields"
            if total is None and answer is not None and reason is not None:
                total = answer + reason
        usage.append(
            dict(
                completion_tokens=total,
                reasoning_tokens=reason,
                reasoning_chars=chars,
                answer_tokens=answer,
                breakdown=method,
                deadline=payload.get("deadline", False),
                limit=limit,
                band=band(total),
            )
        )
        answers.append(msg.get("content") or "")
        finish.append(pick["finish_reason"])
    return dict(answers=answers, usage=usage, finish=finish, seconds=round(elapsed, 6))


def unit_end(text, start):
    """Only independently delimited answers are eligible for prefix credit."""
    if text.startswith(("{", "["), start):
        try:
            return json.JSONDecoder().raw_decode(text, start)[1]
        except (ValueError, RecursionError):
            return None
    if text.startswith("```", start):
        end = text.find("\n```", start + 3)
        if end >= 0:
            return end + 4
    return None


def repetition(text):
    """Return evidence and a safe cut point. Never search for a better answer."""
    start = len(text) - len(text.lstrip())
    end = unit_end(text, start)
    if end:
        pos = end
        previous = text[start:end]
        count = 1
        for _ in range(3):
            while pos < len(text) and text[pos].isspace():
                pos += 1
            stop = unit_end(text, pos)
            if not stop:
                break
            unit = text[pos:stop]
            if unit != previous:
                if text[end:pos].strip():
                    break
                previous, count = unit, 0
            count += 1
            if count >= 3:
                return dict(kind="answer", cut=end, period=len(unit))
            pos = stop

    if not end and text.startswith(
        (
            "def ",
            "class ",
            "#include ",
            "int ",
            "void ",
            "function ",
            "static ",
            "char ",
            "long ",
            "size_t ",
        ),
        start,
    ):
        # Require three copies of the entire program from a line boundary.
        first_line, newline, _ = text.partition("\n")
        if newline and first_line.strip():
            period = text.find("\n" + first_line + "\n") + 1
            if period and len(text) >= period * 3 and text[period:] == text[:-period]:
                return dict(kind="program", cut=period, period=period)

    # Find a sustained periodic suffix, even when the last copy is partial.
    # A short repeated line inside a program or a JSON value is insufficient.
    if len(text) < 256:
        return None
    anchor = text[-64:]
    at = text.rfind(anchor, max(0, len(text) - 4160), len(text) - 1)
    if at < 0:
        return None
    period = len(text) - 64 - at
    size = max(256, period * 4)
    if size > len(text) or text[-size:-period] != text[-size + period :]:
        return None
    if len(text) < 1024 or (
        period < 1024 and text[-1024:-period] != text[-1024 + period :]
    ):
        return None
    cut = None
    if (
        end
        and len(text) - end >= size
        and text[end:].lstrip()[period:] == text[end:].lstrip()[:-period]
    ):
        cut = end
    return dict(kind="suffix", cut=cut, period=period)


def loop_evidence(record):
    return [
        dict(request=i, **hit)
        for i, text in enumerate(record["answers"])
        if (hit := repetition(text))
    ]


def outcome(record, grader):
    answers = list(record["answers"])
    loops = loop_evidence(record)
    cuts = {hit["request"]: hit["cut"] for hit in loops}
    incomplete = False
    for i, finish in enumerate(record["finish"]):
        if cuts.get(i):
            answers[i] = answers[i][: cuts[i]]
        elif finish in ("length", "repetition") or i in cuts:
            incomplete = True
    result = (
        dict(passed=None, score=None, reason="incomplete")
        if incomplete
        else grader(answers)
    )
    return dict(result, loops=loops) if loops else result
