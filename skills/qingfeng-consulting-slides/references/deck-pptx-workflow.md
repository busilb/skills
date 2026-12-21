# Multi-Slide Proposal Deck & PPTX Packaging Workflow

Use this reference when the user requests a **complete multi-slide deck** (proposal, executive report, review deck) with slide-by-slide speaker script, batch 4K PNG generation, visual QA, and final `.pptx` assembly.

## 1. Standard Project Folder Structure

Create a clean working directory (inside the active workspace or `<scratch>/<deck-slug>/` when no workspace is active):

```text
<deck-slug>/
├── proposal_script.md   # Overall deck design strategy + slide-by-slide copy & speaker notes
├── notes.json           # JSON array of speaker notes aligned 1:1 with slide_01..slide_NN
├── slides/              # Self-contained 1920×1080 HTML+SVG files (slide_01.html .. slide_NN.html)
├── png/                 # 3840×2160 4K PNGs rendered via headless Chrome (slide_01.png .. slide_NN.png)
└── <DeckTitle>.pptx     # Final merged 16:9 PPTX with embedded speaker notes
```

## 2. Five-Stage Execution Pipeline

### Stage A · Dual-Audience Narrative & BEST Topology Mapping
1. Clarify audience roles (e.g., Executive/Owner cares about ROI, risk & timeline; Department Manager cares about bottlenecks, workflow & feasibility).
2. Structure the deck using consulting narrative flow (SCQA: **Cover → Status & Diagnosis → Root Cause → Architecture/Principles → Scenario Solutions → Value Uplift → Phased Roadmap → Governance & Next Steps**).
3. Assign a **distinct BEST diagram (`D01`–`D10` or Preset `A/C/F`)** per slide from `references/best-taxonomy.md`. Avoid repeating the exact same visual layout on adjacent slides.

### Stage B · Slide-by-Slide Script & Speaker Notes
1. Write `proposal_script.md` containing:
   - Overall narrative strategy & audience alignment
   - Per-slide specification: BEST model ID, Action Title (≤16 chars), Subtitle/Scope Boundary, 2–4 char anchors, Bottom Knowledge Crystal (≤24 chars), and concise verbal speaker script (30s–120s per slide).
2. Export the per-slide verbal scripts to `notes.json` (plain JSON array of strings in exact slide order) so they are embedded into PowerPoint Presenter View automatically.

### Stage C · Batch 4K HTML+SVG Generation & Rendering
1. Author `slides/slide_01.html` … `slides/slide_NN.html` following `references/html-4k-rendering.md` (`1920×1080`, Path 1).
   - Use dark navy (`#10233F`) **only** for Cover / Section Break / Closing slides; use crisp fog-white (`#F7F8FA`) for all content slides.
2. Batch-render all slides to `3840×2160` lossless PNG via headless Chrome (`2×` scale):

```bash
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DIR="/path/to/<deck-slug>"
for f in "$DIR"/slides/slide_*.html; do
  base=$(basename "$f" .html)
  "$CHROME" --headless=new --disable-gpu \
    --window-size=1920,1080 --force-device-scale-factor=2 --hide-scrollbars \
    --screenshot="$DIR/png/${base}.png" \
    "file://$f" 2>/dev/null
done
```

### Stage D · Full-Deck Visual Inspection & Targeted Fix
1. Inspect rendered PNGs in parallel batches (e.g., 5 slides per turn) using `read_file`.
2. Check every slide for:
   - Zero text clipping, overlap, or labels spilling outside SVG shapes
   - High contrast on all captions (never light gray text over light tint)
   - Consistent top chrome (`18% #E85D04 + 82% #1B365D`), bottom crystal bar, and page counter (`01 / NN`)
3. Fix any visual defects directly in the affected `.html` file(s) and re-render only the changed slide(s) (cap automatic retries at 1 round).

### Stage E · Merge into 16:9 PPTX (with Speaker Notes)
Run the bundled `scripts/build_pptx.py` using `uv` (zero global environment pollution) or local Python if `python-pptx` is already installed:

```bash
uv run --with python-pptx python3 \
  <skill-dir>/scripts/build_pptx.py \
  --png-dir "$DIR/png" \
  --output "$DIR/<DeckTitle>.pptx" \
  --notes-json "$DIR/notes.json"
```

*Fallback when neither `uv` nor `python-pptx` is available*: Deliver the verified 4K PNG folder + `proposal_script.md`, clearly report the missing `python-pptx` dependency, and provide the exact one-line merge command.
