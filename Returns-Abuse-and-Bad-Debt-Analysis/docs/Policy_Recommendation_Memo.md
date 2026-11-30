# Policy Recommendation Memo: Reducing Refund Abuse and Bad Debt

To: Returns Operations Manager, Finance partner, Customer Experience lead | From: Returns Analytics | Data: synthetic, Jan 2024 to Dec 2025

Sample document written for this portfolio. The project and its data are synthetic.

## Recommendation
We recommend a targeted package instead of a blanket change. It has three parts. High-risk customers move from instant refund to refund-on-receipt. Repeat returners pay a 15% restocking fee on "no longer needed" returns. Item-not-received claims from flagged multi-account addresses go to investigation before they are paid. Replayed on July to December 2025, the package would have saved **$23,453 (15.2% of loss dollars)** and affected **206 good customers (1.18%)**, meaning customers with no realised loss event in that window. Ending instant refunds for everyone saves more ($37,629), but it slows refunds for 23.5% of good customers. We don't think that trade is worth making.

## What is driving the losses
- Most bad debt sits on instant refunds. Bad debt (refund issued, item not back within 30 days) came to $80,032 (2.77% of refund dollars), and 73% of it was instant. Instant refunds pay out in 0.5 days on average against 10.9 days for standard refunds, so the money is out for about 8 days before the item arrives.
- Losses are concentrated in a small group. High-tier customers are 2.7% of active customers and 31.3% of loss dollars. In the test period 59.1% of them had a loss event, compared with 6.3% in the Low tier (9.4x, statistically significant).
- The three largest patterns over 24 months were Serial returners (resale value lost, not fraud) at $182,119, Wardrobing (used high-value item, fast return) at $90,984, and Bad debt (refund issued, item not back within 30 days) at $80,032. The serial returner figure is a cost-to-serve estimate (refund minus resale value on ordinary returns), not a loss, so the package handles it with a restocking fee instead of blocking those customers.
- The stated reason is a weak guide to condition. 12.8% of graded "no longer needed" returns came back used, damaged, empty or wrong, compared with 1.5% for "defective".
- Newer accounts cost more. Accounts opened since 2024 lose $3,009 per 1,000 orders, against $1,391 for accounts opened before 2022.

## Options considered
| Scenario | $ saved (Jul-Dec 2025) | % of loss $ | Good customers affected | % of good customers |
|---|---|---|---|---|
| S1 Disable instant refund for High tier | $10,493 | 6.8% | 120 | 0.69% |
| S2 Receipt-before-refund over $X, all customers | $16,770 | 10.8% | 267 | 1.53% |
| S3 Receipt-before-refund over $X, Medium + High tier | $7,585 | 4.9% | 42 | 0.24% |
| S4 Disable instant refund for everyone | $37,629 | 24.3% | 4,111 | 23.53% |
| S5 Restocking fee on no-longer-needed, repeat returners | $7,109 | 4.6% | 128 | 0.73% |
| S6 Investigate INR claims at cluster addresses | $5,851 | 3.8% | 0 | 0.00% |
| S7 Recommended package (S1 + S5 + S6) | $23,453 | 15.2% | 206 | 1.18% |

## How the risk tier works
Customers earn points for behavior we can see in the prior 18 months: a 90-day return rate of 50% or more, a high share of order dollars returned, condition mismatches, INR claims, refunds where the item never arrived, an address shared with clustered INR claims, and a new account. High is 4+ points and Medium is 2-3. A logistic regression on the following six months shows each rule is associated with higher odds of a loss event. The point weights are judgment calls. The strongest are a clustered INR address (11.2x odds), a condition mismatch (3.6x) and a high 90-day return rate (3.1x).

## Customer impact and safeguards
- Affected good customers still get a full refund. It arrives about 11 days later instead of the same day.
- Under the proposal, tiers are reviewed monthly and a customer with no loss event for six months goes back to Low.
- Each policy in the package includes an appeal path through customer service.

## Decision requested and next steps
1. Approve a 12-week pilot of the package in one region with a matched control region.
2. Finance to confirm the 30-day bad debt rule and the savings method.
3. Customer Experience to set the acceptable contact-rate increase (guardrail) before launch.

## Assumptions and limits
- The 70% denial rate for INR claims from flagged addresses (S6) is an assumption with no source. S6 shows 0 good customers affected by construction: anyone with an INR claim is not a good customer, and a wrongly denied genuine claim costs nothing in the model.
- Resale recovery rates by condition (new 90%, open-box 70%, used 35%, damaged 10%, wrong item 5%, empty box 0%) are assumed, not measured.
- A "good customer" is an active customer with no realised loss event in the replay window. Harm to customers who would have had a loss later is not counted, and the cost of a slower refund is not priced.
- Savings assume no change in customer behavior, count the 15% restocking fee as fully saved, cover one 6-month window (July to December 2025) that includes the Q4 peak, and leave out implementation cost.
- Tier validation runs on synthetic data where each customer keeps one behavior segment for all 24 months, and the score inputs (INR claims, condition mismatches, refunds with no item back) overlap the loss-event definition. Read the 9.4x lift (AUC 0.67) as an upper bound on how well the score would work on real data.
- Point weights are judgment calls, not fitted to the data.
- The 15% loss-reduction goal (BRD G4) was fitted to what the recommended package achieves (15.2%), so it is a design target, not an independent test.

All figures come from a synthetic dataset built for this analysis, so treat the dollar values as illustrative. The method is the part that carries over to real data.
