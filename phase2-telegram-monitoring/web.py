#!/usr/bin/env python3
"""
Flask Web UI for Telegram Channel Monitoring
Provides message browsing, filtering, and search functionality
"""

import json
from flask import Flask, render_template, request
from lib.db import Database
from lib.config import load_config

app = Flask(__name__)

# Load configuration
config = load_config()
db_path = config['settings'].get('db_path', 'data/telegram.db')
db = Database(db_path)

# Extract channel list for dropdown
CHANNELS = [ch['username'] for ch in config['channels']]


@app.route('/')
def index():
    """Main page - message list with default 30-day filter"""
    # Get filter parameters
    page = int(request.args.get('page', 1))
    per_page = 20
    offset = (page - 1) * per_page

    date_range = request.args.get('range', '30')  # Default: 30 days
    channel = request.args.get('channel', '').strip()
    keyword_str = request.args.get('keyword', '').strip()

    # Parse keywords (comma-separated)
    keywords = None
    if keyword_str:
        keywords = [k.strip() for k in keyword_str.split(',') if k.strip()]

    # Convert date range to days (None for "all")
    days = None if date_range == 'all' else int(date_range)

    # Query messages
    messages = db.query_messages(
        channel=channel if channel else None,
        days=days,
        keywords=keywords,
        limit=per_page,
        offset=offset
    )

    # Count total for pagination
    total_count = db.count_messages(
        channel=channel if channel else None,
        days=days
    )
    total_pages = (total_count + per_page - 1) // per_page

    # Parse URLs from JSON string for display
    for msg in messages:
        if msg.get('urls'):
            try:
                msg['urls_list'] = json.loads(msg['urls'])
            except (json.JSONDecodeError, TypeError):
                msg['urls_list'] = []
        else:
            msg['urls_list'] = []

    return render_template(
        'index.html',
        messages=messages,
        channels=CHANNELS,
        current_page=page,
        total_pages=total_pages,
        total_count=total_count,
        # Current filter values
        selected_range=date_range,
        selected_channel=channel,
        keyword_input=keyword_str
    )


@app.route('/message/<int:msg_id>')
def message_detail(msg_id):
    """Message detail view (optional)"""
    msg = db.get_message_by_id(msg_id)

    if not msg:
        return "Message not found", 404

    # Parse URLs
    if msg.get('urls'):
        try:
            msg['urls_list'] = json.loads(msg['urls'])
        except (json.JSONDecodeError, TypeError):
            msg['urls_list'] = []
    else:
        msg['urls_list'] = []

    return render_template('message_detail.html', message=msg)


if __name__ == '__main__':
    print("🌐 Starting Telegram Job Monitor Web UI")
    print("📡 Open browser: http://localhost:5000")
    print("📊 Database:", db_path)
    print("🔍 Channels:", len(CHANNELS))
    app.run(debug=True, host='127.0.0.1', port=5000)
