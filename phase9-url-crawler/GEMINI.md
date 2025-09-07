# Gemini Code Assistant Context

## Project Overview

This project is a Python-based data processing pipeline called the "Crypto Project Smart Discovery System". Its primary purpose is to automatically crawl a predefined list of URLs (from a SQLite database or CSV file) that contain articles about cryptocurrency projects. It then uses the `crawl4ai` library to extract the content of these articles into Markdown format. This content is processed by a Large Language Model (LLM) using the OpenAI or Anthropic API to extract structured information about the crypto projects mentioned.

The system saves both the original, raw Markdown content and the structured, LLM-processed data to the local filesystem. The architecture is designed to be modular, with separate components for data input, web crawling, LLM interaction, and data storage.

## Building and Running

### 1. Environment Setup

First, install the necessary Python dependencies from the `requirements.txt` file:

```bash
pip install -r requirements.txt
```

### 2. API Key Configuration

The project uses an `.env` file to manage API keys and other secrets. Copy the example file and then add your API key(s):

```bash
cp .env.example .env
# Now, edit the .env file to add your OpenAI or Anthropic API key.
```

### 3. Running the Application

The main entry point for the application is `src/main.py`. You can run it from the command line, specifying the confidence level of the articles to process:

```bash
# Process articles with a 'high' confidence score
python src/main.py --confidence high
```

## Development Conventions

*   **Architecture**: The project follows a four-layer architecture: Business Logic, Storage Service, Coordination Control, and Analysis/Display. This promotes separation of concerns and modularity.
*   **Dependencies**: Key Python libraries include `crawl4ai` for crawling, `openai` and `anthropic` for LLM access, and `python-dotenv` for environment management.
*   **Configuration**: Configuration is handled via environment variables loaded from an `.env` file. See `.env.example` for a template.
*   **Data Flow**: The pipeline follows a clear sequence:
    1.  Read URLs from SQLite/CSV.
    2.  Crawl web pages and convert to Markdown.
    3.  Save the raw Markdown.
    4.  Send content to an LLM for structured data extraction.
    5.  Save the processed, structured data.
*   **Error Handling**: The system is designed to be resilient. A failure in processing a single URL is logged, and the process continues with the next URL.
*   **Modularity**: The codebase is organized into distinct modules for different functionalities (e.g., `crawl`, `llm`, `storage`, `coordinator`), which can be found in the `src` directory.
