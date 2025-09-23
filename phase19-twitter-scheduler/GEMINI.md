# Gemini Code Assistant Context

## Project Overview

This project is a Python-based command-line tool for automatically scheduling and publishing tweets to Twitter using the X (formerly Twitter) API v2. It is designed to be run as a script that scans for input files, parses them, and posts the content according to a schedule.

### Key Features:

*   **Input formats:** Supports both CSV and JSON files for defining tweet content.
*   **Tweet types:** Can publish both single tweets and multi-tweet threads.
*   **Media uploads:** Supports attaching images (JPG, PNG, GIF, WebP) to tweets.
*   **Scheduling:** Allows for both immediate posting and scheduling posts for a future time.
*   **Configuration:** Uses a `config.yaml` file for flexible configuration of paths, API settings, and posting behavior.
*   **Credential Management:** Securely manages Twitter API credentials using a `.env` file.
*   **Error Handling:** Includes mechanisms for retrying failed posts and logging errors.
*   **File Management:** Automatically backs up or deletes processed files.

### Core Technologies:

*   **Language:** Python 3.8+
*   **Key Libraries:**
    *   `tweepy`: For interacting with the Twitter API v2.
    *   `requests`: For handling media uploads.
    *   `pandas`: For parsing CSV files.
    *   `PyYAML`: For loading the `config.yaml` file.
    *   `python-dotenv`: For loading environment variables from `.env`.
    *   `pytz`: For timezone handling.

### Architecture:

The project follows a modular structure:

*   `main.py`: The main entry point of the application. It orchestrates the entire process from configuration loading to final summary reporting.
*   `src/config.py`: Manages loading configurations from `config.yaml` and environment variables from `.env`.
*   `src/file_parser.py`: Scans for and parses input files (CSV/JSON), validating the data.
*   `src/scheduler.py`: Contains the logic for scheduling, sorting, and executing the posting plan. It handles waiting for scheduled times and the intervals between tweets in a thread.
*   `src/twitter_client.py`: A client that encapsulates all interactions with the Twitter API, including authentication, posting tweets, and uploading media.

## Building and Running

### 1. Installation

Install the required Python dependencies:

```bash
pip3 install -r requirements.txt
```

### 2. Configuration

1.  **API Credentials:**
    Copy the example environment file and fill in your Twitter API v2 credentials.

    ```bash
    cp .env.example .env
    ```

    Edit the `.env` file with your `CLIENT_ID`, `CLIENT_SECRET`, `ACCESS_TOKEN`, and `REFRESH_TOKEN`.

2.  **System Configuration:**
    Modify `config.yaml` to adjust settings like input format, posting intervals, timezone, and file handling preferences.

### 3. Running the Application

To run the scheduler, execute the main script:

```bash
python3 main.py
```

The script will scan the `posts/csv` and `posts/json` directories (based on the configuration), parse the files, and execute the posting schedule.

### 4. Running Tests

The project does not have a formal test suite in the `tests/` directory. However, each module in `src/` has a `if __name__ == "__main__":` block that can be used for basic testing of that module's functionality.

## Development Conventions

*   **Style:** The code generally follows PEP 8 style guidelines.
*   **Logging:** The application uses the standard `logging` module to provide detailed logs to both the console and a daily log file stored in the `logs/` directory.
*   **Modularity:** The code is well-structured into modules with distinct responsibilities (config, parsing, scheduling, API client).
*   **Error Handling:** Custom exceptions (`ConfigError`, `FileParseError`, `SchedulerError`, `TwitterAPIError`) are used to handle specific error conditions gracefully.
*   **Dependencies:** Project dependencies are managed via `requirements.txt`.
