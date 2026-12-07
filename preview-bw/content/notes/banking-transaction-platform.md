---
title: How the Banking Transaction Platform works
kind: project
project: banking-transaction-platform
status: draft
date: 2026-12-06
summary: One set of fraud rules run three ways (a file, Kafka, and Spark Structured Streaming), plus a dashboard that falls back to an in-browser simulator when there's no backend.
tags: Kafka, PySpark, Structured Streaming, FastAPI, WebSocket
---

## The problem

Most teams don't start on Spark. They start with a script that reads a file, move to a message broker when the script can't keep up, and reach for a distributed stream processor when one consumer isn't enough. Each step changes how the system fails and how you support it. This project runs the same fraud rules at all three stages so the trade-offs sit side by side.

The data is synthetic: 200,000 PaySim-style transactions (about 11 MB compressed). No real accounts.

## The three modes

**File mode.** A generator writes transactions to a JSON file and the fraud detector reads it in one batch. Easy to reason about, nothing to operate, and nothing happens until the batch runs.

**Kafka mode.** A producer streams transactions to the `banking-transactions` topic. A consumer applies the rules and publishes hits to `fraud-alerts`. Alerts now arrive as transactions do, and the questions become consumer lag, offsets and what happens when the consumer restarts.

**Spark Structured Streaming.** A PySpark job reads from Kafka, applies the same rules across a cluster, and writes to `fraud-alerts` and `processed-transactions`. Checkpointing lets it resume after a crash. The support questions are now about micro-batches, checkpoints and executors.

## The rules

| Rule | What it flags |
|---|---|
| `HIGH_AMOUNT` | Any transaction above $200,000 |
| `BALANCE_DRAIN` | A transfer or cash-out over $10,000 that leaves the origin balance at $0 |
| `TRANSFER_SPIKE` | A transfer above $150,000 |
| `DATASET_FRAUD` | A transaction labelled as fraud in the source data |

They are fixed thresholds, not a model. That's deliberate: when an alert fires, anyone can say which rule fired and why.

## The dashboard

A FastAPI server replays the dataset through the rules and pushes each batch to the browser over a WebSocket. The dashboard shows a live feed with fraud rows highlighted, an alerts panel with the rules that fired, and charts for transaction types and detections per rule.

GitHub Pages can't run the server, so the page falls back to a JavaScript simulator that generates transactions and applies the same rules in the browser. The public demo is that simulation, and this site labels it as one.

## Where it breaks

- The file-mode detector in `src/fraud_detector.py` still uses older thresholds (for example $5,000 for a high amount), so it doesn't match the other modes yet. That needs fixing before the "same rules everywhere" claim fully holds.
- The README quotes throughput figures for each mode, but the repo has no benchmark that reproduces them, so I've left them out here until one exists.
- The rules are static. Real fraud teams tune thresholds per segment and combine rules with models; this project shows the plumbing, not the detection science.

## What a customer would ask

How do I know the consumer is keeping up? What happens to alerts while Spark restarts? Can I replay a day of transactions after changing a rule? The plan for the next version of the demo is an incident drill that answers them: break something, watch the symptoms, follow the runbook, resolve it.
