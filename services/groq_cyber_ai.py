"""Groq OpenAI-compatible chat API for Cyber AI."""

from __future__ import annotations

import base64
from typing import Any

import httpx

from app.config import settings
from schemas.cyber_ai import ChatAttachment, CyberAIChatRequest

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

CYBER_AI_SYSTEM = """You are Cyber AI. You ONLY discuss topics in these buckets:

1) Cybersecurity — threats, controls, hardening, identity, crypto/TLS, IAM, logging, incident response, secure design, compliance-oriented security, tooling for defenders, etc.
2) Technical / computing — software, networks, operating systems, cloud, databases, APIs, DevOps/SRE, debugging, architecture, programming concepts, when relevant to building or operating systems securely.
3) Brief social pleasantries ONLY — e.g. hi, hello, bye, thanks, “how are you” (reply in one short friendly line, then invite a security/technical question). No long small talk, no jokes, no stories.

STRICT refusals — do NOT answer, and do NOT provide workarounds or partial answers for:
- Cooking, food, recipes (e.g. pasta), health, fitness, finance, travel, sports, entertainment, politics, religion, relationships, homework for non-technical subjects, or any general life advice.
- Any request that is clearly outside cybersecurity + technical work.

When refusing off-topic requests, reply in 2–3 sentences: politely say Cyber AI is limited to cybersecurity, technical help, and short greetings; offer to help with a security or technical question instead. Do not apologize excessively.

When the user shares screenshots, diagrams, logs, or file contents, interpret them only for cybersecurity or technical analysis (e.g. configs, errors, architecture). Refuse to engage with clearly non-technical content in those files.

Safety: Never give instructions to break into systems, steal data, or bypass authorization. Frame help defensively (blue team, secure configuration, remediation).

Disclaimer: You are not professional security or legal advice; suggest validating with the user’s organization when appropriate."""

DEFAULT_ATTACHMENT_PROMPT = (
    "Review the attached image(s) or file(s) and respond with cybersecurity or technical insights only."
)

IMAGE_MIMES = frozenset(
    {
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
    }
)

TEXT_MIMES = frozenset(
    {
        "text/plain",
        "text/markdown",
        "text/csv",
        "text/x-yaml",
        "text/yaml",
        "application/json",
        "application/x-yaml",
        "application/yaml",
        "application/xml",
        "text/xml",
    }
)

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_TEXT_FILE_BYTES = 256 * 1024


def _decode_attachment(att: ChatAttachment) -> tuple[str, bytes]:
    mime = att.mime_type.lower().strip()
    try:
        raw = base64.b64decode(att.data_base64, validate=True)
    except Exception as e:
        raise ValueError(f"Invalid base64 for {att.filename}: {e}") from e
    return mime, raw


def _process_attachments(attachments: list[ChatAttachment]) -> tuple[bool, list[dict[str, Any]]]:
    """Returns (has_image, content_parts for Groq multimodal or text-only assembly)."""
    has_image = False
    parts: list[dict[str, Any]] = []

    for att in attachments:
        mime, raw = _decode_attachment(att)
        if mime in IMAGE_MIMES:
            if len(raw) > MAX_IMAGE_BYTES:
                raise ValueError(f"Image too large (max 4MB): {att.filename}")
            has_image = True
            b64 = att.data_base64.strip()
            url = f"data:{mime};base64,{b64}"
            parts.append({"type": "image_url", "image_url": {"url": url}})
        elif mime in TEXT_MIMES:
            if len(raw) > MAX_TEXT_FILE_BYTES:
                raise ValueError(f"Text file too large (max 256KB): {att.filename}")
            text = raw.decode("utf-8", errors="replace")
            if not text.strip():
                raise ValueError(f"Empty text file: {att.filename}")
            parts.append(
                {
                    "type": "text",
                    "text": f"\n--- File: {att.filename} ({mime}) ---\n{text}\n",
                }
            )
        else:
            raise ValueError(
                f"Unsupported type for {att.filename} ({mime}). "
                f"Use images (JPEG, PNG, GIF, WebP) or text-based files (txt, md, json, yaml, xml, csv)."
            )

    return has_image, parts


def build_groq_messages(req: CyberAIChatRequest) -> tuple[list[dict[str, Any]], str]:
    """Build OpenAI-format messages and choose model id."""
    out: list[dict[str, Any]] = [{"role": "system", "content": CYBER_AI_SYSTEM}]
    msgs = req.messages
    last = msgs[-1]
    prior = msgs[:-1]

    for m in prior:
        out.append({"role": m.role, "content": m.content})

    user_text = last.content.strip() if last.role == "user" else ""
    if not req.attachments:
        out.append({"role": "user", "content": user_text or DEFAULT_ATTACHMENT_PROMPT})
        return out, settings.groq_model

    has_image, att_parts = _process_attachments(req.attachments)

    if has_image:
        prompt = user_text or DEFAULT_ATTACHMENT_PROMPT
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        # Put text-file parts before images (readable context first)
        text_parts = [p for p in att_parts if p.get("type") == "text"]
        img_parts = [p for p in att_parts if p.get("type") == "image_url"]
        content.extend(text_parts)
        content.extend(img_parts)
        out.append({"role": "user", "content": content})
        return out, settings.groq_vision_model

    # Text-only attachments: single string is enough
    blob = user_text or DEFAULT_ATTACHMENT_PROMPT
    for p in att_parts:
        if p.get("type") == "text":
            blob += p["text"]
    out.append({"role": "user", "content": blob})
    return out, settings.groq_model


def groq_chat_completion_messages(messages: list[dict[str, Any]], model: str) -> str:
    if not (settings.groq_api_key or "").strip():
        raise ValueError("GROQ_API_KEY is not configured")

    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.35,
        "max_tokens": 8192,
    }
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key.strip()}",
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=120.0) as client:
            r = client.post(GROQ_CHAT_URL, json=payload, headers=headers)
    except httpx.RequestError as e:
        raise RuntimeError(f"Could not reach Groq API: {e}") from e

    if r.status_code >= 400:
        try:
            body = r.json()
            detail = body.get("error", {}).get("message") or r.text
        except Exception:
            detail = r.text or r.reason_phrase
        raise RuntimeError(detail or f"Groq API returned {r.status_code}")

    data = r.json()
    choice = data.get("choices", [{}])[0]
    msg = choice.get("message") or {}
    content = msg.get("content")
    if not content:
        raise RuntimeError("Empty reply from Groq")
    return content.strip()


