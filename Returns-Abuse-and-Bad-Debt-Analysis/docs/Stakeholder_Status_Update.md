# Weekly Status: Returns Risk & Bad Debt Dashboard

Sample document written for this portfolio. The project and its data are synthetic.

Subject: [Status] Returns Risk & Bad Debt Dashboard, week 4 | Overall: AMBER

Hi team,

Quick update on the returns risk and bad debt work.

## Summary
AMBER: analysis and design done, dashboard build not started. The SQL analysis, risk tiers, policy simulation and the Excel what-if model are done and reconcile to the SQL outputs. For the dashboard we have a CSV extract, a build spec and a design preview image; no Tableau or QuickSight workbook exists yet, so Dashboard v1 (planned for week 4) is behind. In the July to December 2025 replay, the recommended package would have saved $23,453 (15.2% of loss dollars) and affected 1.18% of good customers. We'd like a pilot decision next week.

## Done this week
- Wrote 12 SQL queries: data quality, return rate, cycle time, bad debt, risk features, risk tiers, cohorts and the policy simulation.
- Checked the risk tiers on held-out months. High tier had a 59.1% loss-event rate against 6.3% for Low (chi-square p < 0.001).
- Shared the Excel what-if model (excel/Returns_Risk_Model.xlsx) so Finance can change thresholds and see the savings move.
- Cleaned 556 flagged raw records (duplicates, null reasons, negative prices) across 12 checks.

## Numbers
| Metric | Value |
|---|---|
| Return rate (24 months) | 15.4% |
| Bad debt $ / % of refund $ | $80,032 / 2.77% |
| Share of bad debt on instant refunds | 73% |
| High tier: share of customers / share of loss $ | 2.7% / 31.3% |
| Recommended package savings (6-month replay) | $23,453 |

## Next week
- Walk Finance through the savings method and the 30-day bad debt rule (Finance partner).
- Agree on the customer-contact guardrail for the pilot (Customer Experience lead).
- Pick the BI tool (Tableau or QuickSight) and start the dashboard build from dashboard/dashboard_spec.md.
- Scope the daily refresh job with the data engineer.

## Risks and asks
- Decision needed by next Friday: pilot region and start date (Returns Operations Manager).
- Risk: abusers may move to new accounts. Monthly re-scoring and the new-account rule cover this.

Thanks,
Returns Analytics
