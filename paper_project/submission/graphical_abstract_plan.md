# Graphical Abstract Plan

## Description (Textual Blueprint)

Because the current environment is not guaranteed to support image generation, the following is a precise textual description of the intended graphical abstract. It can be rendered by a designer or generated using a diagramming tool (e.g., TikZ, Draw.io, or matplotlib) in the final submission stage.

### Overall Layout

A **horizontal flow diagram** from left to right, consisting of five stages connected by directed arrows. The diagram occupies a single row, with a title banner above and a status footnote below.

### Stage 1: LLM (Left)
- **Icon**: A stylized neural-network or brain icon (low saturation, warm gray tone).
- **Label**: "LLM Agent"
- **Sub-label**: "DeepSeek / ChatGPT / GPT-4"
- **Color**: Light warm gray fill (#F5F5F0), dark charcoal border.

### Stage 2: Training-Period Evolution (Left-Center)
- **Icon**: A circular loop arrow suggesting iterative refinement.
- **Label**: "Train-Only Evolution"
- **Sub-label**: "Generations 0 → N\nSelection by train metrics only"
- **Color**: Light warm beige fill (#F0EEE5), dark charcoal border.
- **Arrow from Stage 1**: Solid dark arrow ("Prompt → Response → Factor Code").

### Stage 3: Frozen Factor Library (Center)
- **Icon**: A stack of documents or a lock icon.
- **Label**: "Frozen Factor Library"
- **Sub-label**: "Immutable snapshot at train end\nNo further modifications allowed"
- **Color**: Light warm amber fill (#F5EFE0), dark charcoal border.
- **Arrow from Stage 2**: Solid dark arrow ("Elite factors promoted").
- **Key visual element**: A **lock symbol** overlaid on the box to emphasize immutability.

### Stage 4: Independent Holdout Audit (Right-Center)
- **Icon**: A magnifying glass or a check-mark shield.
- **Label**: "Independent Holdout Audit"
- **Sub-label**: "Out-of-sample metrics computed\nNo feedback to training pipeline"
- **Color**: Light warm sage fill (#E8F0E5), dark charcoal border.
- **Arrow from Stage 3**: Solid dark arrow ("Holdout evaluation").

### Stage 5: Audit Report (Right)
- **Icon**: A document with a checkmark.
- **Label**: "Audit Report"
- **Sub-label**: "Factor cards, lineage table,\nleakage status, holdout metrics"
- **Color**: Light warm blue-gray fill (#E5EAF0), dark charcoal border.
- **Arrow from Stage 4**: Solid dark arrow ("Final evidence package").

### Critical Visual Element: No-Feedback Arrow (Red Prohibition)

Between **Stage 4 (Holdout Audit)** and **Stage 2 (Train-Only Evolution)**, draw a **dashed red arrow pointing backward** (from Stage 4 to Stage 2) with a **red circle-slash (prohibition symbol)** over it.

- **Label**: "NO FEEDBACK"
- **Color**: Red (#C44B4B) for the arrow and prohibition symbol.
- **Purpose**: This is the single most important visual message of the abstract. It must be immediately legible and must dominate the viewer's attention.

### Status Footnote

Below the entire flow diagram, place a centered footnote in a subtle gray box:

> **Current Status**: Protocol Design Complete. Empirical validation on real A-share data is pending. Diagram represents the intended workflow, not yet validated results.

### Design Notes

- **Palette**: Low-saturation, warm tones. No blue-purple gradients or highly saturated backgrounds. Ample whitespace between stages.
- **Typography**: Clean sans-serif font (e.g., Helvetica, Arial, or Inter). Stage labels in bold, sub-labels in regular weight at 80% size.
- **Aspect Ratio**: Approximately 3:1 (width:height) for journal layout compatibility.
- **Accessibility**: High contrast between text and background. Icons should be simple and not rely on color alone to convey meaning.

---

**Label**: `PLACEHOLDER_RESULT` — This is a design blueprint. The actual graphical abstract will be rendered after the empirical validation stage, once the real workflow is finalized. `REAL_A_SHARE_DATA_PENDING` / `REAL_DEEPSEEK_RUN_PENDING`.
