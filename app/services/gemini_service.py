"""Integration with Google's Gemini model for recipe extraction."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Optional

import google.generativeai as genai
from fastapi import HTTPException, status
from pytube import YouTube
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)

from app.core.config import SETTINGS
from app.models.recipe import RecipeCreate, RecipeLinkRequest

_PROMPT_TEMPLATE = """You are a culinary data extractor. Use ONLY the provided YouTube metadata and transcript excerpt to decide whether the video contains a concrete cooking recipe.\nReturn a single JSON object that strictly matches the given schema.\nIf amounts are missing, infer sensible integers or decimals.\nUnits must be common cooking units (pieces, slices, tsp, tbsp, g, ml, pinch).\nestimated_time_minutes is the total time (prep + cook).\n'link' must echo the YouTube URL if absent in the extracted data.\n'text' should be concise step-by-step instructions (one paragraph).\n'tags' should be 3–8 short slugs (e.g., 'vegetarian', 'grilled').\n'category' must be one of: Breakfast, Lunch, Dinner, Snack, Dessert, Drink, Other.\nIf the transcript does NOT describe a cooking recipe, respond with an empty JSON object.\n\nYouTube URL: {url}\n\nVideo Metadata:\n{metadata}\n\nTranscript Excerpt:\n{transcript}\n\nJSON schema:\n{schema}\n\nReturn ONLY valid JSON with no commentary."""

_model: Optional[genai.GenerativeModel] = None
_YOUTUBE_ID_PATTERN = re.compile(
    r"(?:v=|youtu\.be/|shorts/|embed/|v/)([A-Za-z0-9_-]{11})"
)


def _extract_json_payload(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end >= start:
        cleaned = cleaned[start : end + 1]

    return cleaned


def _extract_video_id(url: str) -> Optional[str]:
    match = _YOUTUBE_ID_PATTERN.search(url)
    if match:
        return match.group(1)
    return None


async def _fetch_transcript(video_id: str) -> Optional[str]:
    def _get() -> Optional[str]:
        try:
            entries = YouTubeTranscriptApi.get_transcript(video_id, languages=["en"])
        except (NoTranscriptFound, TranscriptsDisabled):
            return None
        except Exception:
            return None
        if not entries:
            return None
        return " ".join(chunk.get("text", "") for chunk in entries if chunk.get("text"))

    return await asyncio.to_thread(_get)


async def _fetch_metadata(url: str) -> Optional[dict[str, Optional[str]]]:
    def _get() -> Optional[dict[str, Optional[str]]]:
        try:
            yt = YouTube(url)
            title = getattr(yt, "title", None)
            description = getattr(yt, "description", None)
            keywords = getattr(yt, "keywords", None) or []
        except Exception:
            return None
        return {
            "title": title,
            "description": description,
            "keywords": ", ".join(keywords),
        }

    return await asyncio.to_thread(_get)


def _ensure_model() -> genai.GenerativeModel:
    api_key = SETTINGS.gemini_api_key
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API key is not configured",
        )
    model_name = SETTINGS.gemini_model_name
    if "/" not in model_name:
        model_name = f"models/{model_name}"

    global _model
    if _model is None:
        genai.configure(api_key=api_key)
        _model = genai.GenerativeModel(model_name)
    return _model


async def extract_recipe_from_youtube(link_request: RecipeLinkRequest) -> RecipeCreate:
    model = _ensure_model()
    schema = json.dumps(RecipeCreate.model_json_schema(), indent=2)
    url = str(link_request.url)

    metadata: dict[str, Optional[str]] = {
        "title": link_request.title,
        "description": link_request.description,
        "keywords": ", ".join(link_request.keywords) if link_request.keywords else None,
    }

    if not all(metadata.values()):
        fetched_metadata = await _fetch_metadata(url)
        if fetched_metadata:
            for key, value in fetched_metadata.items():
                if not metadata.get(key):
                    metadata[key] = value

    metadata_values = {
        key: (metadata.get(key) or "").strip() for key in ("title", "description", "keywords")
    }
    metadata_text = "Title: {title}\nDescription: {description}\nKeywords: {keywords}".format(
        **metadata_values
    ).strip()
    has_metadata = any(metadata_values.values())

    transcript_text = link_request.transcript
    if not transcript_text:
        video_id = _extract_video_id(url)
        if video_id:
            transcript_text = await _fetch_transcript(video_id)

    transcript_text = (transcript_text or "").strip()
    transcript_excerpt = transcript_text[:4000]
    has_transcript = bool(transcript_excerpt)

    if not has_metadata and not has_transcript:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Unable to retrieve metadata or transcript for this video. "
                "Provide title/description/transcript in the request to continue."
            ),
        )

    prompt = _PROMPT_TEMPLATE.format(
        url=url,
        schema=schema,
        metadata=metadata_text if has_metadata else "(no metadata)",
        transcript=transcript_excerpt if has_transcript else "(no transcript)",
    )

    response = await asyncio.to_thread(model.generate_content, prompt)
    if not response or not response.candidates:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini did not return a response",
        )

    text = response.text or ""
    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini returned an empty response",
        )

    print("Gemini raw response:", text)

    cleaned = _extract_json_payload(text)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        print("Gemini JSON decode error for response:", cleaned)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini response was not valid JSON",
        ) from exc

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Gemini could not extract a recipe from this link",
        )

    try:
        recipe = RecipeCreate.model_validate(payload)
    except Exception as exc:  # pydantic validation error
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Gemini response did not match the expected schema",
        ) from exc

    # Ensure the original link is preserved if Gemini omitted it.
    if not recipe.link:
        recipe.link = url

    return recipe
