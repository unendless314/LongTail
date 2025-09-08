# Project Overview

This project is a "Crypto Project Discovery System" designed to automatically identify and analyze cryptocurrency projects from web articles. It functions as a data processing pipeline that reads a list of URLs, crawls the web content, extracts key information using Large Language Models (LLMs), and then stores this data in a structured format. The primary goal is to create a database of cryptocurrency projects, which can be used for investment analysis, market research, and trend identification.

The system is built in Python and utilizes a modular, four-layer architecture:

*   **Business Logic Layer**: Handles data input (from SQLite or CSV), web crawling, and interaction with LLMs (OpenAI and Anthropic).
*   **Storage Service Layer**: Manages the storage of raw HTML content, processed structured data, event logs, and progress tracking.
*   **Coordinator Control Layer**: Orchestrates the overall workflow, scheduling tasks and managing the data flow between the different components.
*   **Analytics and Display Layer**: Provides progress reporting and analysis of the collected data.

The project is well-documented, with clear architectural diagrams and a detailed breakdown of each component's responsibilities.

# Building and Running

The project is designed to be run from the command line.

## Setup

1.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configure environment variables:**
    *   Copy the example environment file:
        ```bash
        cp .env.example .env
        ```
    *   Edit the `.env` file to include the necessary API keys for the LLM providers (OpenAI, Anthropic) and any other required configurations.

## Execution

The main entry point for the application is `src/main.py`. It can be run with the following command:

```bash
python src/main.py [options]
```

### Options

*   `--confidence [high|medium|low]`: Filters the articles to be processed based on a predefined confidence score. Defaults to `high`.
*   `--dry-run`: Executes the script in a "dry run" mode, which shows the articles that would be processed without actually performing any crawling or data extraction.
*   `--limit [number]`: Restricts the number of articles to be processed. This is useful for testing and debugging.

## Testing

The project uses `pytest` for testing. The tests are located in the `tests/` directory and mirror the structure of the `src/` directory.

To run the tests, execute the following command:

```bash
pytest
```

# Development Conventions

*   **Modular Architecture**: The codebase is organized into distinct modules with specific responsibilities, promoting a clean separation of concerns.
*   **Single-Directional Dependency**: The architecture follows a single-directional dependency rule, where upper layers can depend on lower layers, but not vice-versa.
*   **Error Isolation**: The system is designed to be resilient, with a single URL processing failure not affecting the overall workflow.
*   **Externalized State**: The processing state is stored externally, allowing for the possibility of resuming the process from the point of failure.
*   **Event-Driven Design**: Key operations within the system generate event logs, which can be used for monitoring, debugging, and auditing purposes.
*   **Testing**: The project has a dedicated `tests/` directory with a structure that mirrors the `src/` directory. This indicates a commitment to unit and integration testing.
