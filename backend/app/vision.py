import json
import os

import google.generativeai as genai

from .models import ExtractedLabelData

_EXTRACTION_PROMPT = """You are transcribing text from a photograph of an alcohol beverage label \
for a compliance verification tool. Read the image carefully and return ONLY a JSON object \
(no markdown fences, no commentary) with exactly these keys:

- brand_name: the brand name as printed on the label
- class_type: the class/type designation (e.g. "Kentucky Straight Bourbon Whiskey")
- alcohol_content: the alcohol content exactly as printed, including any proof designation \
(e.g. "45% Alc./Vol. (90 Proof)")
- net_contents: the net contents exactly as printed (e.g. "750 mL")
- government_warning_text: transcribe the ENTIRE government warning statement verbatim, \
preserving exact letter case, punctuation, and wording. Do not paraphrase, correct spelling, \
or normalize case. Replace any line breaks within it with a single space.
- warning_heading_bold_guess: true or false - your best-effort visual judgment on whether the \
"GOVERNMENT WARNING" heading appears in a bolder/heavier font weight than the surrounding body \
text. This is a best-effort visual signal only, not a certain answer.
- country_of_origin: country of origin if stated on the label, else null
- producer_name_address: name and address of the bottler/producer if stated, else null

If a field is not visible or not present on the label, use null for that field. Return valid \
JSON only, matching those keys exactly."""

_model = None


def _get_model():
    global _model
    if _model is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Copy backend/.env.example to backend/.env "
                "and add a free Google AI Studio key."
            )
        genai.configure(api_key=api_key)
        model_name = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
        _model = genai.GenerativeModel(model_name)
    return _model


def _clean_json_text(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return text.strip()


def extract_label_fields(image_bytes: bytes, mime_type: str) -> ExtractedLabelData:
    model = _get_model()
    response = model.generate_content(
        [
            _EXTRACTION_PROMPT,
            {"mime_type": mime_type, "data": image_bytes},
        ],
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            temperature=0,
        ),
    )
    raw = _clean_json_text(response.text)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Vision model returned unparseable JSON: {raw[:500]}") from exc

    return ExtractedLabelData(
        brand_name=data.get("brand_name"),
        class_type=data.get("class_type"),
        alcohol_content=data.get("alcohol_content"),
        net_contents=data.get("net_contents"),
        government_warning_text=data.get("government_warning_text"),
        warning_heading_bold_guess=data.get("warning_heading_bold_guess"),
        country_of_origin=data.get("country_of_origin"),
        producer_name_address=data.get("producer_name_address"),
    )
