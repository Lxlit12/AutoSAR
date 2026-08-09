# AUTOSAR

## Agentic & RAG-Driven Financial Compliance

AUTOSAR is an AI-powered financial compliance system that combines machine learning, Retrieval-Augmented Generation (RAG), and multi-agent AI to automate the investigation of suspicious financial transactions.

The system follows an end-to-end pipeline:

Transaction Data → Fraud Detection → Risk Identification → RAG-based Legal Research → Multi-Agent Investigation → Compliance Decision

---

## Overview

Traditional AML (Anti-Money Laundering) systems can identify suspicious transactions, but investigating those transactions against financial regulations often requires significant manual effort.

AUTOSAR addresses this by combining a high-precision machine learning fraud detection model with an agentic investigation workflow.

The system first identifies potentially suspicious transactions using XGBoost. Suspicious cases are then passed to specialized AI agents that retrieve relevant regulatory information, analyze the case, and assist in generating an investigation outcome.

---

## Architecture

```text
                    Transaction Data
                          │
                          ▼
                ┌───────────────────┐
                │  Fraud Detection  │
                │      XGBoost      │
                └─────────┬─────────┘
                          │
                    Suspicious Case
                          │
                          ▼
                ┌───────────────────┐
                │  Agentic Workflow │
                └─────────┬─────────┘
                          │
              ┌───────────┼───────────┐
              ▼           ▼           ▼
          Research     Analysis    Compliance
            Agent        Agent        Agent
              │           │           │
              └───────────┼───────────┘
                          ▼
                   RAG Knowledge Base
                          │
                          ▼
                Investigation Result
