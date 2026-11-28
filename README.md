# FraudShield Memory

**An explainable agentic fraud detection system that uses shared, governed memory to connect multi-stage account-takeover signals and retrieve confirmed historical attack patterns.**

> **Project status: pre-implementation.** This repository has just been initialized. No application code exists yet, and nothing in this document describes working software — every feature listed is **planned** unless marked otherwise. **Implemented features: none.** No benchmark results, screenshots, demo links, or deployment claims are made or implied.

Built for **[ContextCon: Remember Everything](https://www.hackerearth.com/community/challenges/hackathon/contextcon-remember-everything/)** — Challenge 03, *"Remember the Attacker"* (Agentic Fraud Detection), organized by YugabyteDB. Submission deadline: **17 January 2027**.

---

## 1. Overview

FraudShield Memory is a planned multi-agent investigation system for **account takeover (ATO)** fraud. Specialized detection agents — identity, device/session, payment, graph-correlation, historical-retrieval — normally start from zero each session and see only their own slice of the evidence. This project explores whether agents equipped with a **shared, governed memory layer** (Meko, built on YugabyteDB) can connect individually-weak signals into a coherent attack narrative, reuse validated knowledge from earlier investigations, and produce **explainable allow / step-up / hold / block** recommendations.

The LLM is used **only to draft human-readable investigation reports** — never to create facts and never to score risk. All detections derive from stored events, frozen rules, and analyst-validated knowledge.

## 2. Problem statement

Account takeover unfolds in stages: credential-stuffing or phishing yields access → login from a new device → password reset and recovery-contact change → beneficiary addition → small "test" transaction → larger cash-out. Each step can appear benign in isolation; the decisive signal is the **sequence and relationship** among events. Rule-based engines apply static per-event thresholds, and channel-siloed detectors score logins, payments, devices and identity changes separately — so the attack is fragmented across windows and teams while every individual alert fires weak.

Public reporting underscores the scale (cited, not ours):

- **Javelin Strategy & Research – 2026 Identity Fraud Study** (2025 data, published Apr 2026): account takeover remained the costliest fraud type at **> US $15B in 2025** (−4% YoY) affecting **6M consumers (+18% YoY)**. [1]
- **RBI — Annual Report 2024-25** (29 May 2025): digital transactions were **99.9% of non-cash retail payment volume** in FY2024-25. [2]
- **RBI — Report on Trend and Progress of Banking in India 2024-25** (29 Dec 2025): **23,879** bank frauds ≥ ₹1 lakh, involving **₹34,771 crore**; card/internet frauds ≈ **13.5k cases (~56% by count) but only ~₹520 crore by value** — high-frequency probes mirroring ATO patterns. [3]

**Under-addressed problem:** fraud teams lack an auditable way for agents to retain and reuse **case-level attack knowledge** — not raw events — across sessions, devices, accounts and time, without leaking it across customers or tenants.

## 3. Planned architecture

> Diagram depicts the planned design. Nothing here is implemented yet.

```mermaid
flowchart LR
  subgraph Src["Synthetic event sources"]
    L[Login] --> GW
    D[Device/IP] --> GW
    P[Payments/UPI] --> GW
    S[Support chat] --> GW
    R[Recovery flows] --> GW
  end
  GW["FastAPI gateway<br/>normalize · validate · assign case_id"] --> YB[("YugabyteDB<br/>users · accounts · devices · events · edges · decisions · audit · benchmark")]
  GW -->|case-scoped hypothesis| DP1[["Meko datapack: signals-raw (unverified, TTL)"]]
  subgraph Agents["Agent layer (deterministic Python orchestrator)"]
    A1[Identity agent]; A2[Device/Session agent]; A3[Payment agent]; A4[Graph correlation agent]; A5[Historical-retrieval agent]
  end
  YB --> A1 & A2 & A3 & A4 & A5
  DP1 --> A1 & A2 & A3 & A4 & A5
  A5 --> DP2[["Meko datapack: confirmed-patterns (promoter-approved)"]]
  A5 --> KB[["Meko knowledge base: playbooks & risk rules (hybrid search)"]]
  A1 & A2 & A3 & A4 & A5 --> DE[Decision engine<br/>weighted rules, frozen thresholds]
  DE --> T4[("decisions + audit_log")]
  DE --> AN[LLM: report narrative only] --> UI[Streamlit investigation console]
  Analyst[Human analyst] -->|approve / reject promotion| DP2
