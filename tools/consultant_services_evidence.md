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
| Email | 75 messages | 2 | 150 | 1–2 business days |
| Follow-up / appointment requests | 30 requests | 4 | 120 | 2–5 business days |
| Website FAQ | 40 questions | 3 | 120 | 2–5 business days |
| Documents / data entry | 40 records | 4 | 160 | 3–7 business days |
| Marketing drafts | 4 drafts | 30 | 120 | 1–3 business days |

These inputs are illustrative assumptions, not observed measurements or service-specific averages. Net time assumes routine human review; actual savings may be lower or zero. Do not add across overlapping workflows. Setup windows are preliminary planning estimates, not historical delivery data or universal guarantees; confirm scope, access, approved content and integrations before scheduling. The receptionist target reflects the existing basic-setup offer, not a promise of custom integrations in 24 hours. Implementation is scoped separately from the AI Business Assessment. Existing assessment pricing and recommendation guarantee remain unchanged.

## Verification trail

The original PDF helper failed with `ModuleNotFoundError: pypdf`. It was backed up and changed to use native macOS PDFKit via argument-based `subprocess.run`, without package installation. A real execution extracted 28 Intuit pages and 40 BDC pages into profile scratch files. Supporting quotes below were mechanically checked against that extracted text using the citation ledger.

## Sources

[1] https://digitalasset.intuit.com/render/content/dam/intuit/sbseg/en_ca/blog/downloadable-assets/ebook/the-growth-gap-canada.pdf
    > "The efficiency gains extend across business sizes, with micro-firms saving an average of 5.7 hours per week"
    > "Intuit QuickBooks commissioned an online survey of 1200 leaders of small and medium businesses (1-250 employees) across each of the UK, AUS and Canada (totally 3600) were conducted in September 2025."
[2] https://www.bdc.ca/globalassets/digizuite/51604-artificial-intelligence-imperative-canada-entrepreneurs.pdf
    > "Overall, almost all businesses that use AI found some benefits to using it, with time savings/improved efficiency being the top one (44%) (Figure 10)."
    > "Base included owners who had selected at least one AI tool (n=813). Those who did not know were excluded from the calculation base. Multiple answers were allowed; therefore, totals exceed 100%."
