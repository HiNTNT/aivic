# Consultant service-menu evidence

Applies to `ai-consultant-victoria-bc/index.html#services`.

## Published Canadian research

- Intuit QuickBooks, November 2025: Canadian micro-firms reported average AI time savings of **5.7 hours per week**. The report describes a survey of 1,200 Canadian SMB leaders with businesses of 1–250 employees. Quote location: printed page 21 (PDF page 22); methodology: printed page 26 (PDF page 27).[1]
- BDC, September 2024: **44%** of AI-using SME respondents reported the combined time-savings / efficiency / faster-complex-task-completion benefit. This is a respondent percentage, not average hours. Figure 10 uses an AI-tool-user base of 813, excludes “don’t know,” and allows multiple answers.[2]

Both are self-reported research, not AiVic customer outcomes, controlled causal estimates, or a forecast for each service. Intuit is vendor-commissioned; its micro-firm subgroup size and exact hours-average calculation are not specified. Do not substitute the unverified 6.7-vs-5.1 claim, UK results, an “up to” number, or a median for the published Canadian average.

## Service-row planning assumptions — not external findings

| Workflow | Assumed weekly volume | Assumed net minutes saved each | Calculated minutes/week | Provisional setup window |
|---|---:|---:|---:|---|
| Receptionist | 60 calls | 3 | 180 | Within 24 hours, basic configuration |
| Email | 75 messages | 2 | 150 | next day |
| Follow-up / appointment requests | 30 requests | 4 | 120 | next day |
| Website FAQ | 40 questions | 3 | 120 | next day |
| Documents / data entry | 40 records | 4 | 160 | 3–7 business days |
| Marketing drafts | 4 drafts | 30 | 120 | next day |
| HiNTNT | Scope-dependent | Not estimated | Not estimated | 7 days |
| Automated Content Gen & Posting | Scope-dependent | Not estimated | Not estimated | 2 days |
| Automated Video Content Creation | Scope-dependent | Not estimated | Not estimated | 24 hours |

The next-day revisions and new 2-day/24-hour setup targets were supplied directly by Sean. They are not independently measured delivery histories. No per-service time-saving numbers were invented for the two added automation services. HiNTNT is requested at 7 days. Its high-intent demand research, opportunity prioritisation and human-reviewed response-draft description were checked against the local project’s product documentation and source UI; no client-specific pilot terms, sensitive data or results are reproduced. The three added services have no invented numeric savings.

These inputs are illustrative assumptions, not observed measurements or service-specific averages. Net time assumes routine human review; actual savings may be lower or zero. Do not add across overlapping workflows. Setup windows are preliminary planning estimates, not historical delivery data or universal guarantees; confirm scope, access, approved content and integrations before scheduling. The receptionist target reflects the existing basic-setup offer, not a promise of custom integrations in 24 hours. Implementation is scoped separately from the AI Business Assessment. Existing assessment pricing and recommendation guarantee remain unchanged.

## Research hero artwork

- Created original desktop (1600×900) and phone (800×1200) layouts in the supplied references’ cream/evergreen Christmas style, using cropped clock and evergreen photographic details from Sean’s second poster. This is a new composition using supplied imagery, not a claim of newly generated photography.
- Editable self-contained sources: `tools/consultant-hero-desktop.svg` and `tools/consultant-hero-mobile.svg`. Browser-rendered JPEG exports live inside the already-deployed consultant-page directory; its existing recursive cPanel copy task covers both images.
- The graphic uses the verified Intuit 5.7-hour Canadian micro-firm average, not the reference’s unverified CFIB 5.4-hour claim. Both versions say the figure is a survey average, not AiVic results or a guarantee. The graphic and normal-size HTML caption distinguish selected next-day services from universal setup promises and retain scope/content/access conditions.
- No poster pricing, plan inclusions, client outcomes, fabricated savings, new trackers, external libraries or motion were imported. The responsive picture selects separate mobile artwork rather than squeezing fine print into a desktop banner; accessible alternate text, readable caption and the original linked research paragraphs remain present. JPEG URLs use content-derived versions to avoid stale artwork.

## Verification trail

The original PDF helper failed with `ModuleNotFoundError: pypdf`. It was backed up and changed to use native macOS PDFKit via argument-based `subprocess.run`, without package installation. A real execution extracted 28 Intuit pages and 40 BDC pages into profile scratch files. Supporting quotes below were mechanically checked against that extracted text using the citation ledger.

## Sources

[1] https://digitalasset.intuit.com/render/content/dam/intuit/sbseg/en_ca/blog/downloadable-assets/ebook/the-growth-gap-canada.pdf
    > "The efficiency gains extend across business sizes, with micro-firms saving an average of 5.7 hours per week"
    > "Intuit QuickBooks commissioned an online survey of 1200 leaders of small and medium businesses (1-250 employees) across each of the UK, AUS and Canada (totally 3600) were conducted in September 2025."
[2] https://www.bdc.ca/globalassets/digizuite/51604-artificial-intelligence-imperative-canada-entrepreneurs.pdf
    > "Overall, almost all businesses that use AI found some benefits to using it, with time savings/improved efficiency being the top one (44%) (Figure 10)."
    > "Base included owners who had selected at least one AI tool (n=813). Those who did not know were excluded from the calculation base. Multiple answers were allowed; therefore, totals exceed 100%."
