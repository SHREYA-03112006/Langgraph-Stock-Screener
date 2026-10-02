# 📈 LangGraph Stock Screener

A beginner-friendly AI-powered stock screening agent built while learning **LangGraph, LLMs, tools, and agentic workflows**.
This project uses **LangGraph** to create an AI agent that can understand natural-language stock queries, decide when to use a stock screening tool, retrieve stock information, and return the results.

## 🧠 What This Project Demonstrates
- Building an AI agent with **LangGraph**
- Using **Llama 3.2** as the local LLM
- Running LLMs locally with **Ollama**
- Creating and using **custom tools**
- Managing agent **state**
- Connecting nodes and tools through a LangGraph workflow
- Using **yFinance** for stock market data

## ⚙️ Tech Stack
- Python
- LangGraph
- LangChain
- Ollama
- Llama 3.2
- yFinance

## 🔄 How It Works
```text
User Query
    ↓
LangGraph Agent
    ↓
LLM (Llama 3.2)
    ↓
Decides whether a tool is needed
    ↓
Stock Screener Tool
    ↓
Stock Data
    ↓
LLM processes the results
    ↓
Final Response
