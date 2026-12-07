---
title: How the KPI Variance Explainer works
kind: project
project: kpi-variance-explainer
status: draft
date: 2026-12-06
summary: A LangGraph agent on Databricks that can only get numbers from six governed SQL functions, and a check that blocks any answer whose figures don't match them.
tags: Databricks, LangGraph, Unity Catalog, RAG, MLflow
---

## The problem

A bank's management asks the same question every month: why did this KPI move, and what should we do about it? An analyst answers it by pulling numbers from three systems and writing commentary by hand. An LLM can write the commentary in seconds, but a confident sentence with one wrong figure in it is worse than no answer at all. So the design question was never "can the model explain a variance?" It was "how do I make it impossible for a wrong number to reach the reader?"

The bank is Northlake Bank, which is fictional. Every client, deal and figure in the project is synthetic.

## What happens when you ask a question

1. The question goes to a LangGraph agent running in a Hugging Face Space.
2. The agent picks from six Unity Catalog SQL functions, such as `get_kpi`, `variance_drivers` and `pipeline_conversion`. It passes arguments, never SQL. Arguments are validated and bound as parameters.
3. For definitions ("what counts as revenue?"), it retrieves from the bank's glossary in Databricks Vector Search. The SQL functions, the Power BI measures and the agent all follow that one glossary.
4. A writer drafts the answer from the tool results.
5. The number check compares every figure in the draft against the tool results.
6. If a figure doesn't match, the draft goes back with the mismatch. After two failed retries the commentary is withheld and the reader sees only the tool tables.

**Show your work** under each answer opens the tool calls, the SQL that ran, the definitions used and the result of the number check.

## Why the model never writes SQL

Text-to-SQL demos well and supports badly. When a customer reports a wrong number, you want to trace it to one function and one set of arguments, not to a query the model invented that morning. Governed functions give you that trace, and Unity Catalog permissions apply to them like any other object.

## Underneath the agent

A daily serverless Databricks job moves synthetic data from bronze to silver to gold Delta tables. Silver applies data-quality rules and quarantines bad rows. Gold is a star schema with a GL reconciliation control; when a break appears, the agent cites the SOP for who owns it and how to escalate.

## How I know it works

Fifteen questions with expected figures written by the data generator, independent of the SQL and the agent, scored in MLflow. Run of Nov 25, 2026:

| Metric | Target | Result |
|---|---|---|
| Number accuracy | 100% | 100% |
| Tool selection | ≥ 95% | 100% |
| Groundedness (LLM judge) | ≥ 90% | 86% |
| Retrieval relevance (LLM judge) | ≥ 85% | 100% |
| Guardrails | 2/2 | 2/2 |

Both groundedness misses had the right numbers in the wrong sentence. The number check can't catch that kind of error; the judge did. The full scorecard is in the repo.

## Where it breaks

- The number check blocks wrong figures. It doesn't stop the model from framing a cause too strongly, so commentary is a draft for a person to review.
- The public demo allows 5 questions per visit, 300 characters per question, and a cap per hour across visitors. If Databricks is unavailable, the Space shows recorded answers to the four suggested questions.
- It uses a personal access token kept in Space secrets. A real rollout would use a service principal.

## Handing it to a bank

Governed tools in Unity Catalog, one glossary shared by the agent, SQL and DAX, data-quality and reconciliation controls in the pipeline, and an evaluation set that can be re-run on every change. It is a prototype meant to hand to a technology team, not a production system.
