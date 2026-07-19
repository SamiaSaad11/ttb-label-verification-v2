# TTB Label Verification Prototype

A standalone proof-of-concept that compares an alcohol beverage label image against the
data submitted on a label application, and flags anything that doesn't match. Built around
the discovery notes from TTB's Label Compliance Division: agents spend a large share of
their day on routine field-by-field matching (brand name, ABV, net contents, warning
statement), need results in a few seconds or they'll just go back to doing it by eye, and
need an interface simple enough for agents across a wide range of tech comfort levels.

This is a prototype only. It does not integrate with COLA and is not wired into any
production TTB system.

## What it does

- **Single label verification**: submit the application fields + a photo of the label,
  get a field-by-field match / needs-review / mismatch breakdown plus an overall verdict.
- **Batch verification**: submit a CSV manifest (one row per label) alongside all the
  label images for a batch, and get results for every label in one request.
- Reads the label image with a vision model, then runs the extracted text through
  rule-based comparison logic (see "How it works" below) — the model is only used for
  transcription, not for making the pass/fail decision itself.

## Architecture

- **Backend**: Python, FastAPI. Handles image upload, calls a vision model to transcribe
  label fields, and runs the comparison logic.
- **Frontend**: React (Vite), plain CSS (no UI framework) — kept deliberately simple:
  large text, high-contrast status colors, no more than two screens (single / batch).
- **Vision/OCR**: Google Gemini API (`google-generativeai` SDK). See "Why a vision model"
  below for why this was chosen over traditional OCR.

## Setup & run instructions

### Prerequisites

- Python 3.11+
- Node 18+
- A free Google AI Studio API key: https://aistudio.google.com/apikey (no credit card
  required for the free tier)

### 1. Backend

```
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
copy .env.example .env       # Windows; use `cp` on macOS/Linux
```

Open `.env` and paste your Gemini API key after `GEMINI_API_KEY=`.

```
uvicorn app.main:app --reload --port 8000
```

The API is now running at `http://localhost:8000`. Check `http://localhost:8000/api/health`.

### 2. Frontend

In a second terminal:

```
cd frontend
npm install
copy .env.example .env       # Windows; use `cp` on macOS/Linux
npm run dev
```

Open `http://localhost:5173`.

### 3. Try it with the sample labels

The `sample-labels/` folder has four generated test images and `generate.py` (requires
Pillow) if you want to regenerate or add more. To try the single-label flow, use
`sample-labels/old_tom.jpg` with:

| Field | Value |
|---|---|
| Beverage type | Distilled spirits |
| Brand name | OLD TOM DISTILLERY |
| Class/type | Kentucky Straight Bourbon Whiskey |
| Alcohol content | 45% Alc./Vol. (90 Proof) |
| Net contents | 750 mL |

That one should pass every check. The other three sample images are deliberately wrong
in different ways — see "Test scenarios" below.

For batch mode, use the "Download a template CSV" link in the UI and fill in a row per
image, or see `sample-labels/` filenames as a starting point.

### Running backend tests

```
cd backend
pip install -r requirements-dev.txt
pytest
```

## How it works

1. The agent submits application data (brand name, class/type, alcohol content, net
   contents, beverage type) plus a label image, or a batch of both via CSV manifest.
2. The backend sends the image to a Gemini vision model with a prompt that asks it to
   transcribe specific fields verbatim — including preserving exact letter case on the
   warning statement, since that's what the case-sensitivity check depends on.
3. Each field is compared against the submitted value with different logic depending on
   what kind of mismatch actually matters:
   - **Government warning statement**: compared against the canonical required wording
     (27 CFR 16.21) as an exact, case-sensitive string match. A label with the correct
     words but a title-cased heading ("Government Warning:" instead of "GOVERNMENT
     WARNING:") is flagged as a mismatch — this was called out directly in the discovery
     notes as something agents actually catch and reject.
   - **Brand name / class-type**: an exact case-insensitive match is treated as a pass
     (with a note that it differs only in case) rather than a mismatch, since agents
     already treat "STONE'S THROW" vs. "Stone's Throw" as the same brand. Anything else
     is scored with a text-similarity ratio; close-but-not-exact values are flagged
     "needs review" instead of auto-failed, since judgment calls like this are exactly
     what should stay with a human.
   - **Alcohol content / net contents**: parsed into numeric values (with unit
     conversion for net contents) and compared with a tolerance, so a label reading
     "45.05%" against an application of "45%" doesn't get flagged over rounding.
4. Each field gets a verdict of `match`, `review`, or `mismatch`. The overall result is
   `pass` if every field matches, `fail` if anything is a clear mismatch, otherwise
   `needs_review`.

## Why a vision model instead of traditional OCR

Two interview notes drove this decision directly:
- Jenny mentioned that agents currently reject any label they can't read cleanly (bad
  angle, glare, poor lighting) and ask for a resubmission — a stretch goal was handling
  those photos rather than rejecting them outright. A vision-capable LLM handles skewed
  or lower-quality photos far better than a traditional OCR + layout-parsing pipeline,
  natively and without extra preprocessing work.
- The warning-statement check depends on transcribing exact letter case; a vision model
  asked to transcribe verbatim does this reliably in a single pass.

The trade-off is that this requires outbound internet access to a third-party API,
which Marcus flagged as a concern based on the scanning vendor pilot. That concern was
specifically about integrating with COLA in production, which is explicitly out of
scope for this prototype ("years away, realistically" per the IT notes) — but it's worth
calling out here as something to revisit before any real deployment. A fully local
OCR (e.g. Tesseract) pipeline was considered and would remove that dependency entirely,
at the cost of materially worse accuracy on imperfect photos and needing hand-written
layout-parsing logic to isolate each field. Given the "AI-powered" framing of this
project and the time-boxed scope, the vision-model approach was the better fit here.

## Batch upload format

The batch endpoint expects a CSV manifest with these columns, matched to images by
`filename`:

```
filename,beverage_type,brand_name,class_type,alcohol_content,net_contents,country_of_origin,producer_name_address
old_tom.jpg,distilled_spirits,OLD TOM DISTILLERY,Kentucky Straight Bourbon Whiskey,45% Alc./Vol. (90 Proof),750 mL,,"Old Tom Distillery, Bardstown, KY"
```

`country_of_origin` and `producer_name_address` are optional — leave the cell blank (or
omit the columns entirely) to skip that comparison for a row.

`beverage_type` must be one of `distilled_spirits`, `wine`, `beer`. The UI has a
"Download a template CSV" link that generates this format directly.

## Assumptions & simplifications

- The canonical government warning text is taken from 27 CFR 16.21. This should be
  double-checked against the authoritative text on ttb.gov before any real compliance
  use — it was not sourced from a live lookup in this exercise.
- ABV tolerance is one value per beverage category for distilled spirits (0.15
  percentage points) and beer (0.3) — see `backend/app/constants.py`. Wine tolerance
  follows the 27 CFR 4.36(a) bracket: 1.5 points at or below 14% ABV, 1.0 points above
  14% ABV, based on the submitted (applied-for) ABV.
- The vision model's guess at whether the "GOVERNMENT WARNING" heading is bold is
  surfaced as an informational field only (`warning_heading_bold_guess`) and does not
  factor into the pass/fail verdict — detecting font weight reliably from a flattened
  photo isn't something a vision model can guarantee, so this is a hint for the agent to
  visually confirm, not an automated check.
- `country_of_origin` and `producer_name_address` are optional application fields. When
  submitted, they're compared against the label extraction the same way brand name /
  class-type are (case-insensitive exact match passes, close matches are flagged "needs
  review", see `COUNTRY_OF_ORIGIN_REVIEW_THRESHOLD` / `PRODUCER_ADDRESS_REVIEW_THRESHOLD`
  in `backend/app/constants.py`). When left blank — the common case for domestic
  products, where country of origin isn't applicable — the field is omitted from the
  verdict entirely rather than flagged as missing.

## Known limitations / trade-offs

- **Outbound network dependency**: verification requires a live call to Google's Gemini
  API. A production deployment behind a restrictive firewall would need either an
  allowlisted egress path or a local-OCR fallback (see "Why a vision model" above).
- **No persistence**: results are not stored anywhere; each request is stateless. Given
  Marcus's note about PII/retention policy considerations for any real deployment, this
  sidesteps that question entirely for the prototype rather than half-solving it.
- **No authentication**: this is a standalone demo with no login/session system.
- **Batch concurrency is capped** (`BATCH_CONCURRENCY` env var, default 5) to stay within
  free-tier API rate limits. A production deployment on a paid tier could raise this for
  faster large batches (Sarah mentioned batches of 200-300 during peak season).
- **Photo quality still has a floor**: an image where a field genuinely isn't legible
  will come back with a null extraction for that field, which is surfaced as "needs
  review" rather than a false pass or fail — but it's not magic; illegible is still
  illegible.
- **Model naming**: the specific Gemini model name in `.env` (`GEMINI_MODEL`) may need
  to be updated over time as Google retires/renames model aliases — this is exposed as
  a config value specifically so it doesn't require a code change.
- **Cold starts on Render's free tier**: both services spin down after a period of
  inactivity. The *first* request after idle time can take 30-60 seconds while the
  backend spins back up, which is well outside the ~5 second bar from the discovery
  notes. Once warm, real end-to-end verification runs in ~2-3 seconds. A paid Render
  tier (or any always-on host) removes this entirely; it's a hosting-tier limitation
  of the free deployment, not a property of the verification pipeline itself.

## Deployment

Deployed on Render — backend as a web service, frontend as a static site. `render.yaml`
in the repo root defines both, but since the frontend needs to know the backend's live
URL at build time, deploy the backend first:

1. **Backend**: Render dashboard → New → Web Service → connect this repo → set root
   directory to `backend`. Build command: `pip install -r requirements.txt`. Start
   command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Add environment
   variables `GEMINI_API_KEY` (your key) and `GEMINI_MODEL` (`gemini-flash-lite-latest`).
   Deploy, then copy the resulting URL (e.g. `https://ttb-label-verification-backend.onrender.com`).
2. **Frontend**: New → Static Site → same repo → root directory `frontend`. Build
   command: `npm install && npm run build`. Publish directory: `dist`. Add environment
   variable `VITE_API_BASE_URL` set to the backend URL from step 1. Deploy, then copy
   the resulting frontend URL.
3. Back on the **backend** service, add/update the `FRONTEND_ORIGIN` environment
   variable to the frontend URL from step 2 (restricts CORS to that origin), and let it
   redeploy.

Live demo: https://ttb-label-verification-frontend.onrender.com
(backend API: https://ttb-label-verification-backend-r9mc.onrender.com)
