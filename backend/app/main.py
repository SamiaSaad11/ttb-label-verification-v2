import asyncio
import csv
import io
import time

from dotenv import load_dotenv

load_dotenv()

import os

from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .constants import BEVERAGE_TYPES, CANONICAL_WARNING_TEXT
from .matching import build_field_verdicts, overall_status_from_fields
from .models import ApplicationData, BatchItemResult, BatchVerifyResponse, VerifyResponse
from .vision import extract_label_fields

app = FastAPI(title="TTB Label Verification Prototype")

_origins = [o.strip() for o in os.environ.get("FRONTEND_ORIGIN", "*").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_BATCH_CONCURRENCY = int(os.environ.get("BATCH_CONCURRENCY", "5"))


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/config")
def config():
    return {"beverage_types": BEVERAGE_TYPES, "canonical_warning_text": CANONICAL_WARNING_TEXT}


async def _verify_one(image_bytes: bytes, mime_type: str, app_data: ApplicationData) -> VerifyResponse:
    start = time.perf_counter()
    extracted = await asyncio.to_thread(extract_label_fields, image_bytes, mime_type)
    fields = build_field_verdicts(app_data, extracted)
    overall = overall_status_from_fields(fields)
    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return VerifyResponse(
        overall_status=overall,
        fields=fields,
        processing_time_ms=elapsed_ms,
        extraction=extracted,
    )


@app.post("/api/verify", response_model=VerifyResponse)
async def verify(
    image: UploadFile = File(...),
    beverage_type: str = Form(...),
    brand_name: str = Form(...),
    class_type: str = Form(...),
    alcohol_content: str = Form(...),
    net_contents: str = Form(...),
    country_of_origin: Optional[str] = Form(None),
    producer_name_address: Optional[str] = Form(None),
):
    if beverage_type not in BEVERAGE_TYPES:
        raise HTTPException(400, f"beverage_type must be one of {BEVERAGE_TYPES}")

    app_data = ApplicationData(
        beverage_type=beverage_type,
        brand_name=brand_name,
        class_type=class_type,
        alcohol_content=alcohol_content,
        net_contents=net_contents,
        country_of_origin=country_of_origin,
        producer_name_address=producer_name_address,
    )
    image_bytes = await image.read()
    try:
        return await _verify_one(image_bytes, image.content_type or "image/jpeg", app_data)
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc


_MANIFEST_COLUMNS = ["filename", "beverage_type", "brand_name", "class_type", "alcohol_content", "net_contents"]
_OPTIONAL_MANIFEST_COLUMNS = ["country_of_origin", "producer_name_address"]


@app.post("/api/verify/batch", response_model=BatchVerifyResponse)
async def verify_batch(
    manifest: UploadFile = File(
        ...,
        description="CSV with columns: " + ", ".join(_MANIFEST_COLUMNS)
        + " (optional: " + ", ".join(_OPTIONAL_MANIFEST_COLUMNS) + ")",
    ),
    files: list[UploadFile] = File(...),
):
    manifest_bytes = await manifest.read()
    reader = csv.DictReader(io.StringIO(manifest_bytes.decode("utf-8-sig")))
    missing_cols = set(_MANIFEST_COLUMNS) - set(reader.fieldnames or [])
    if missing_cols:
        raise HTTPException(400, f"Manifest CSV is missing columns: {sorted(missing_cols)}")

    manifest_by_filename = {row["filename"]: row for row in reader}
    file_bytes_by_name = {f.filename: (await f.read(), f.content_type or "image/jpeg") for f in files}

    semaphore = asyncio.Semaphore(_BATCH_CONCURRENCY)
    start = time.perf_counter()

    async def process(filename: str) -> BatchItemResult:
        row = manifest_by_filename.get(filename)
        if row is None:
            return BatchItemResult(filename=filename, error="No manifest row found for this filename.")
        if row["beverage_type"] not in BEVERAGE_TYPES:
            return BatchItemResult(filename=filename, error=f"Invalid beverage_type '{row['beverage_type']}'.")

        image_bytes, mime_type = file_bytes_by_name[filename]
        app_data = ApplicationData(
            beverage_type=row["beverage_type"],
            brand_name=row["brand_name"],
            class_type=row["class_type"],
            alcohol_content=row["alcohol_content"],
            net_contents=row["net_contents"],
            country_of_origin=row.get("country_of_origin") or None,
            producer_name_address=row.get("producer_name_address") or None,
        )
        async with semaphore:
            try:
                result = await _verify_one(image_bytes, mime_type, app_data)
                return BatchItemResult(filename=filename, result=result)
            except RuntimeError as exc:
                return BatchItemResult(filename=filename, error=str(exc))

    items = await asyncio.gather(*(process(name) for name in file_bytes_by_name))
    total_elapsed_ms = int((time.perf_counter() - start) * 1000)
    return BatchVerifyResponse(items=list(items), total_processing_time_ms=total_elapsed_ms)
