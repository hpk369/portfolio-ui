---
title: How the Northlake Deal Pricing Agent works
kind: project
project: northlake-deal-pricing-agent
status: draft
date: 2026-12-06
summary: A Copilot Studio agent where the language model handles the conversation and a Power Automate flow does the maths, with a human approver for anything below the hurdle.
tags: Copilot Studio, Power Automate, Dataverse, Python, pytest
---

## The problem

A relationship manager wants to know if a loan is priced well enough to approve. The answer depends on RAROC (risk-adjusted return on capital), the bank's pricing floors and its approval matrix. Those are exactly the things a language model should not be trusted to calculate or to waive. The agent's job is to collect the deal terms in plain English, hand them to something deterministic, explain the result with the policy clause behind it, and route anything outside policy to a person.

Northlake Bank is fictional. The 50 clients, the figures and the three policy documents are synthetic.

## What happens on a pricing request

Take `Offer C-0142 a $50M 3-year revolver at SOFR + 125 bp with a 25 bp upfront fee`.

1. Copilot Studio's generative orchestration reads the request and pulls out the client, facility type, amount, tenor, spread and fee.
2. It calls the `Price Deal` agent flow in Power Automate. The flow looks up the client's rating, expected-loss rate and capital rate, and calculates deal RAROC and relationship RAROC.
3. The flow compares the result with the 15% hurdle and the approval matrix. This deal comes back at 16.00% and is approved.
4. A request below the hurdle, or any policy exception, goes to a human approver through Power Automate Approvals. `Price a $75M 5-year term loan for C-0117 at SOFR + 140 bp, 20 bp upfront` comes back at 14.28% and waits for the segment head.
5. Every request, including rejected input, is written to a Dataverse table with both RAROC figures, the policy clause and the final decision.

The agent can't approve anything. It can only report what the flow and the approver decided.

## Policy questions

`What's the minimum spread for a rating-6 client on a 3-year revolver?` is answered from retrieval over the Loan Pricing Policy, the RAROC Methodology and the Approval Matrix. The answer is SOFR + 110 bp, with the clause it comes from: LPP 3.2. Every policy answer cites its clause.

## Keeping the maths honest

Power Automate flows are hard to unit test, so there is a Python mirror of the pricing flow, `raroc_reference.py`, with a pytest suite that runs in CI. Every constant (hurdle, floors, rating bands) lives in one `constants.yaml`, so the policy documents, the reference model and the flow read the same values. Rounding follows the flow exactly: half-up to four decimal places. When the flow and the reference model disagree, the test suite is where it shows up first.

## Where it breaks

- The orchestration can misread a badly written request. Rejected input is written to the audit table too, so those cases can be found and reviewed.
- The reference model mirrors the flow; it doesn't prove the flow is right. Both have to be updated together when the policy changes.
- A fuller README with screenshots, a video and the test scorecard is still to come.

## Handing it to a bank

The pieces a bank's Power Platform team would review first are the flow, the Dataverse audit table, the approval routing and the constants file. Nothing in the agent itself holds a number that matters.
