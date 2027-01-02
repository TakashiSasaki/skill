---
name: amazon-product-comparator
description: Compare, analyze, and evaluate multiple products on Amazon (such as electronics, camera modules, PC peripherals, and hardware). Use when the user provides multiple Amazon links (amzn.asia or amazon.co.jp) or ASINs, asks to compare Amazon products, investigate technical specifications, verify seller authenticity (avoiding accessory-only traps or misleading listings), or create a purchasing and procurement comparison report.
---
# Amazon Product Comparator

A skill for conducting systematic product comparisons on Amazon, verifying listing authenticity, identifying OEM/white-label variations, and compiling professional purchasing evaluation reports.

## When to Use

- The user provides multiple Amazon URLs (including `amzn.asia` shortlinks) or ASINs and wants them compared.
- The user requests a specification matrix, feature analysis, or procurement recommendation for Amazon items.
- The user needs to verify whether listings are complete units or merely accessories/parts (avoiding misleading listings).
- The user asks to audit inconsistent product descriptions (such as incorrect storage media or sensor specs) against real hardware specifications.

## Workflow Steps

### 1. URL Normalization and ASIN Keying

Amazon product URLs often contain varied referral parameters or multiple shortlinks pointing to the identical listing.

- **Resolve canonical ASINs**: When inspecting URLs, immediately extract or resolve the canonical 10-character ASIN (`B0...`).
- **Deduplicate early**: Map all provided links to their respective ASINs before deep analysis. Group duplicate URLs together under a single ASIN entry to avoid redundant browsing and confusion.
- **Batch browser requests**: When navigating multiple Amazon pages using browser tools, batch requests into groups of 2 to 4 items at a time to maintain high reliability and avoid request timeouts or automated rate limits.

### 2. Listing Authenticity and "Accessory-Only" Audit

Technical components and modules frequently suffer from misleading listings where the main image shows a complete device, but the offer is only for a spare part.

- **Check price plausibility**: Compare the listing price against standard market rates for the category. A price at 10% to 30% of typical complete units almost always indicates an accessory (e.g., replacement lens, cable, mounting bracket).
- **Verify variation selections**: Check if the listing contains a dropdown or swatch selector for "color", "size", or "style" where sub-components (e.g., lens only) are mixed with complete units.
- **Scrutinize title and package contents**: Look for subtle suffixes such as `Lens only`, `M12 Mount`, `Bracket only`, or fine-print disclaimers at the bottom of the description (`Camera module not included`).
- **Flag and categorize**: Explicitly flag any item that is not a complete, standalone unit.

### 3. Specification Cross-Validation (Filtering Template Errors)

Amazon listings frequently contain template copy-paste errors introduced by third-party sellers (e.g., webcams erroneously stating "Flash Memory: SD Card").

- **Differentiate host-driven vs. standalone hardware**:
  - Webcams, UVC modules, and capture devices send live video streams to the host device (PC, Android OTG, Linux). They do NOT require internal flash storage or batteries.
  - If a listing mentions SD cards or internal recording for a UVC device, inspect the physical board photos and interface specs. Identify it as a template copy error rather than a physical requirement.
- **Inspect physical hardware details**:
  - Sensor type (CMOS, CCD, rolling vs. global shutter).
  - Optics (lens mount type like M12/CS, field of view / FOV, non-distortion vs. fisheye).
  - Power and interface (USB 2.0 / 3.0, Type-C, required amperage).
- **Cross-check external sources**: Use **Google Search/Browse**, and whenever **Webmux** (`webmux_search`, `webmux_read`, `webmux_inspect`) is bound in the current turn, proactively use it without waiting for `@Webmux` to verify manufacturer datasheets, PDFs, real-world reviews, and X/community reports on hardware quirks or compatibility (using `webmux_read(targets=[...])` for batch URLs and `webmux_search(scope='both')` for web and Japanese X coverage).

### 4. OEM / Supply Chain Identification

Multiple brands on Amazon frequently sell identical hardware produced by the same original design manufacturer (ODM).

- **Trace model numbers**: Look for internal manufacturing codes (e.g., `USB3D1080P02`) in product descriptions, tech specs, or PCB silkscreen photos.
- **Match physical dimensions**: Compare PCB board sizes (e.g., 80 x 16.5 mm), screw hole patterns, and component placements across different brand listings.
- **Inform procurement**: Notify the user when distinct brand listings represent identical internal hardware so they can choose based on real differentiators: price, shipping speed, and seller reputation.

### 5. Deliverable Synthesis and Comparison Matrix

Present findings in a structured, actionable format suitable for decision-makers and purchasing departments.

- **Structured Comparison Matrix**:
  - Key: ASIN (with markdown link to product page)
  - Visual: Product thumbnail image markdown
  - Brand & Model
  - Verified Price (including tax and points where available)
  - Core Technical Specs (Resolution, FPS, Lens FOV, Shutter type)
  - Evaluation & Suitability Status (Recommended, Alternative, Excluded)
- **Procurement Report Deliverable**:
  - When the user indicates the document is for business use, purchasing, or sign-off, create a Google Doc or structured deliverable outlining background, criteria, full matrix, risk audit, and final recommendation.

## Gotchas

- **Bot detection on Amazon**: If direct automated page loads hit access barriers, combine `google:search` with **Webmux** (`webmux_search` / `webmux_read`, when bound in the current turn) for ASIN lookup, search snippets, external spec sheets, and user-provided titles to reconstruct and verify details.
- **Webmux binding**: Do not call `retriever:expand_tools` with `webmux_*` names (custom MCP servers are bound directly by the host environment and return `not_found` there). Always pass the required `mode` argument when calling `webmux_inspect`.
- **Price masking**: Many industrial or MAP (Minimum Advertised Price) items hide the price behind "See price in cart". Deduce the price from point-back percentages (e.g., 158 pt = 15,800 yen) or offer-listing pages.
- **Fisheye vs. Non-Distortion**: Wide angles above 100 degrees come in two distinct optical forms: curved fisheye (suitable for VR180) and rectified non-distortion lenses (suitable for standard displays and machine vision). Always clarify this distinction to avoid mismatched purchases.
