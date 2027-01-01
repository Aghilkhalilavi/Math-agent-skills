---
name: mathlive-intake
description: Review editable LaTeX transcribed from MathLive or OCR against its original source, with explicit uncertainty and byte binding.
---
# MathLive intake
Keep the source immutable. Record its SHA-256, page/region locator, LaTeX text,
and uncertainty list in a draft. Use harness.py intake to store an unverified
record; acknowledge only after checking signs, indices, domain and parentheses
against the source. Never convert recognition success into a mathematical
verdict. No scanner, cloud upload or PDF conversion is called automatically.
