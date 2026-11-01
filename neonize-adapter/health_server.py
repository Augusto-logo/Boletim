import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        configured = os.environ.get("NEONIZE_SESSION_CONFIGURED", "false").lower() in {
            "1",
            "true",
            "yes",
        }
        body = json.dumps(
            {
                "status": "ok",
                "service": "neonize-adapter",
                "process_online": True,
                "session_configured": configured,
                "session_connected": False,
                "integration_ready": False,
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


ThreadingHTTPServer(("0.0.0.0", 8001), HealthHandler).serve_forever()
