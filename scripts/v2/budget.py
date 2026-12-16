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
                thinking.append(delta.get("reasoning_content") or "")
                finish = choice.get("finish_reason") or finish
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
        if pick.get("finish_reason") not in ("stop", "length"):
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


def outcome(record, grader):
    if "length" in record["finish"]:
        return dict(passed=None, score=None, reason="incomplete")
    return grader(record["answers"])
