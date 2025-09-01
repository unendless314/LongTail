"""
Local HTTP fixture server for Live E2E testing.

Provides controllable HTTP endpoints for testing Phase 6 crawling functionality
without external network dependencies.
"""

import http.server
import socketserver
import threading
import time
from pathlib import Path
from typing import Dict, List, Callable
import urllib.parse


class FixtureHTTPRequestHandler(http.server.BaseHTTPRequestHandler):
    """Custom HTTP request handler for testing scenarios."""
    
    def log_message(self, format, *args):
        """Override to suppress logs during testing."""
        pass
    
    def do_GET(self):
        """Handle GET requests with various test scenarios."""
        path = self.path
        parsed = urllib.parse.urlparse(path)
        path_only = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        
        # Record request for verification
        if hasattr(self.server, 'request_log'):
            self.server.request_log.append({
                'method': 'GET',
                'path': path,
                'headers': dict(self.headers),
                'timestamp': time.time()
            })
        
        # Route requests to handlers
        if path_only == '/':
            self._handle_root()
        elif path_only == '/robots.txt':
            self._handle_robots_txt()
        elif path_only == '/blocked':
            self._handle_blocked_content()
        elif path_only == '/redirect':
            self._handle_redirect(query)
        elif path_only == '/large':
            self._handle_large_content(query)
        elif path_only == '/slow':
            self._handle_slow_response(query)
        elif path_only == '/timeout':
            self._handle_timeout()
        elif path_only == '/defi-project':
            self._handle_defi_project()
        elif path_only == '/layer2-update':
            self._handle_layer2_update()
        elif path_only.startswith('/status/'):
            status_code = int(path_only.split('/')[-1])
            self._handle_status_code(status_code)
        else:
            self._handle_404()
    
    def _handle_root(self):
        """Handle root endpoint."""
        html_content = """<!DOCTYPE html>
<html>
<head><title>Test Server</title></head>
<body>
    <h1>Phase 6 Test Server</h1>
    <p>This is a local fixture server for testing.</p>
    <ul>
        <li><a href="/defi-project">DeFi Project Article</a></li>
        <li><a href="/layer2-update">Layer 2 Update</a></li>
        <li><a href="/robots.txt">Robots.txt</a></li>
        <li><a href="/blocked">Blocked Content</a></li>
        <li><a href="/redirect?target=/">Redirect Test</a></li>
        <li><a href="/large?size=1000000">Large Content</a></li>
        <li><a href="/slow?delay=5">Slow Response</a></li>
    </ul>
</body>
</html>"""
        self._send_html_response(200, html_content)
    
    def _handle_robots_txt(self):
        """Handle robots.txt endpoint."""
        robots_content = """User-agent: *
Disallow: /blocked
Disallow: /admin
Allow: /

User-agent: Phase6Crawler
Disallow: /blocked
Allow: /

User-agent: BadBot
Disallow: /
"""
        self._send_text_response(200, robots_content, content_type="text/plain")
    
    def _handle_blocked_content(self):
        """Handle content blocked by robots.txt."""
        html_content = """<!DOCTYPE html>
<html>
<head><title>Blocked Content</title></head>
<body>
    <h1>This content is blocked by robots.txt</h1>
    <p>Phase 6 crawler should not access this page if RESPECT_ROBOTS_TXT=1</p>
</body>
</html>"""
        self._send_html_response(200, html_content)
    
    def _handle_redirect(self, query):
        """Handle redirect scenarios."""
        target = query.get('target', ['/'])[0]
        steps = int(query.get('steps', ['1'])[0])
        
        if steps > 1:
            # Multi-step redirect
            next_target = f"/redirect?target={target}&steps={steps-1}"
            self._send_redirect(302, next_target)
        else:
            # Final redirect
            self._send_redirect(302, target)
    
    def _handle_large_content(self, query):
        """Handle large content responses."""
        size = int(query.get('size', ['100000'])[0])  # Default 100KB
        
        html_header = """<!DOCTYPE html>
<html>
<head><title>Large Content Test</title></head>
<body>
    <h1>Large Content Response</h1>
    <p>This response contains large amounts of text for testing size limits.</p>
    <div id="content">
"""
        
        html_footer = """
    </div>
    <p>End of large content.</p>
</body>
</html>"""
        
        # Generate content to reach target size
        base_content = html_header + html_footer
        remaining_size = max(0, size - len(base_content))
        
        if remaining_size > 0:
            # Fill with repeated text
            filler_text = "This is filler text for testing large responses. " * (remaining_size // 50)
            html_content = html_header + filler_text[:remaining_size] + html_footer
        else:
            html_content = base_content
        
        self._send_html_response(200, html_content)
    
    def _handle_slow_response(self, query):
        """Handle slow response scenarios."""
        delay = float(query.get('delay', ['2.0'])[0])
        
        # Sleep to simulate slow response
        time.sleep(delay)
        
        html_content = f"""<!DOCTYPE html>
<html>
<head><title>Slow Response</title></head>
<body>
    <h1>Slow Response Test</h1>
    <p>This response was delayed by {delay} seconds.</p>
    <p>Used to test timeout handling in Phase 6 crawler.</p>
</body>
</html>"""
        self._send_html_response(200, html_content)
    
    def _handle_timeout(self):
        """Handle timeout scenarios (never responds)."""
        # Just sleep indefinitely without sending response
        time.sleep(30)
    
    def _handle_defi_project(self):
        """Handle DeFi project article content."""
        html_content = """<!DOCTYPE html>
<html>
<head>
    <title>Revolutionary DeFi Protocol Launches on Ethereum</title>
    <meta name="description" content="New decentralized finance protocol introduces innovative features">
</head>
<body>
    <article>
        <h1>Revolutionary DeFi Protocol Launches on Ethereum</h1>
        <div class="meta">
            <span class="author">Crypto News</span>
            <time datetime="2024-01-15T10:30:00Z">January 15, 2024</time>
        </div>
        <div class="content">
            <p>A groundbreaking decentralized finance (DeFi) protocol has officially launched on the Ethereum blockchain, 
            introducing innovative lending mechanisms and yield optimization strategies.</p>
            
            <h2>Key Features</h2>
            <ul>
                <li>Automated liquidity provisioning</li>
                <li>Dynamic interest rate optimization</li>
                <li>Cross-chain compatibility (coming soon)</li>
                <li>Governance token: DEFI</li>
            </ul>
            
            <p>The project's official website is <a href="https://defiprotocol.io">defiprotocol.io</a> where users 
            can access the application and learn more about tokenomics.</p>
            
            <h2>Market Impact</h2>
            <p>Industry experts predict this protocol could significantly impact the DeFi landscape by offering 
            more efficient capital allocation and lower transaction costs.</p>
        </div>
    </article>
</body>
</html>"""
        self._send_html_response(200, html_content)
    
    def _handle_layer2_update(self):
        """Handle Layer 2 scaling update content."""
        html_content = """<!DOCTYPE html>
<html>
<head>
    <title>Major Layer 2 Scaling Solution Update</title>
</head>
<body>
    <article>
        <h1>Major Layer 2 Scaling Solution Update</h1>
        <p>A prominent Layer 2 scaling solution has announced significant improvements to their infrastructure.</p>
        
        <h2>Technical Improvements</h2>
        <ul>
            <li>50% reduction in transaction costs</li>
            <li>Faster finality times</li>
            <li>Enhanced security measures</li>
        </ul>
        
        <p>More details available at their website: <a href="https://layertwo.network">layertwo.network</a></p>
    </article>
</body>
</html>"""
        self._send_html_response(200, html_content)
    
    def _handle_status_code(self, status_code):
        """Handle specific HTTP status codes."""
        if status_code == 404:
            self._handle_404()
        elif status_code == 403:
            self._send_html_response(403, "<h1>403 Forbidden</h1><p>Access denied.</p>")
        elif status_code == 500:
            self._send_html_response(500, "<h1>500 Internal Server Error</h1><p>Server error.</p>")
        else:
            self._send_html_response(status_code, f"<h1>{status_code} Test Response</h1>")
    
    def _handle_404(self):
        """Handle 404 not found."""
        html_content = """<!DOCTYPE html>
<html>
<head><title>404 Not Found</title></head>
<body>
    <h1>404 Not Found</h1>
    <p>The requested resource was not found on this server.</p>
</body>
</html>"""
        self._send_html_response(404, html_content)
    
    def _send_html_response(self, status_code, content, extra_headers=None):
        """Send HTML response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(content.encode('utf-8'))))
        self.send_header('Server', 'Phase6-Test-Server/1.0')
        
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def _send_text_response(self, status_code, content, content_type="text/plain"):
        """Send plain text response."""
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(content.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def _send_redirect(self, status_code, location):
        """Send redirect response."""
        self.send_response(status_code)
        self.send_header('Location', location)
        self.send_header('Content-Length', '0')
        self.end_headers()


class LiveFixtureServer:
    """Local HTTP server for Live E2E testing."""
    
    def __init__(self, host='127.0.0.1', port=0):
        """Initialize server. Port 0 means auto-select available port."""
        self.host = host
        self.port = port
        self.httpd = None
        self.thread = None
        self.request_log = []
    
    def start(self):
        """Start the HTTP server in a background thread."""
        self.httpd = socketserver.TCPServer((self.host, self.port), FixtureHTTPRequestHandler)
        
        # Get the actual port if auto-selected
        self.port = self.httpd.server_address[1]
        
        # Share request log with handler
        self.httpd.request_log = self.request_log
        
        # Start server thread
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        
        # Wait a moment for server to be ready
        time.sleep(0.1)
        
        return f"http://{self.host}:{self.port}"
    
    def stop(self):
        """Stop the HTTP server."""
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
        if self.thread:
            self.thread.join(timeout=1.0)
    
    def clear_request_log(self):
        """Clear the request log."""
        self.request_log.clear()
    
    def get_requests(self):
        """Get copy of request log."""
        return self.request_log.copy()
    
    @property
    def base_url(self):
        """Get the base URL of the server."""
        return f"http://{self.host}:{self.port}"


# Convenience functions for pytest fixtures
def start_fixture_server(host='127.0.0.1', port=0):
    """Start a fixture server and return it."""
    server = LiveFixtureServer(host, port)
    server.start()
    return server