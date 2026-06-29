import os
import sys
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

# Ensure workspace root is in python path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.services import leave_service as svc
from src.models.exceptions import LeaveSystemError

class LeaveRequestHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        # Always allow CORS for development convenience
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        query = parse_qs(parsed_url.query)

        # API Endpoints
        if path == "/api/employees":
            try:
                self.send_json(svc.list_employees())
            except Exception as e:
                self.send_error_json(str(e), 500)
        elif path == "/api/balance":
            try:
                emp_id = int(query.get("emp_id", [0])[0])
                self.send_json(svc.get_balance(emp_id))
            except (ValueError, IndexError):
                self.send_error_json("Invalid or missing employee ID", 400)
            except LeaveSystemError as e:
                self.send_error_json(str(e), 400)
            except Exception as e:
                self.send_error_json(str(e), 500)
        elif path == "/api/requests":
            try:
                emp_id = int(query.get("emp_id", [0])[0])
                self.send_json(svc.get_my_requests(emp_id))
            except (ValueError, IndexError):
                self.send_error_json("Invalid or missing employee ID", 400)
            except LeaveSystemError as e:
                self.send_error_json(str(e), 400)
            except Exception as e:
                self.send_error_json(str(e), 500)
        elif path == "/api/pending":
            try:
                self.send_json(svc.get_pending_requests())
            except LeaveSystemError as e:
                self.send_error_json(str(e), 400)
            except Exception as e:
                self.send_error_json(str(e), 500)
        
        # Static files
        else:
            self.serve_static_file(path)

    def do_POST(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        # Parse request body
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        try:
            data = json.loads(post_data.decode('utf-8')) if post_data else {}
        except json.JSONDecodeError:
            self.send_error_json("Invalid JSON body", 400)
            return

        try:
            if path == "/api/submit":
                emp_id = int(data.get("employee_id"))
                leave_type = data.get("leave_type")
                start_date = data.get("start_date")
                end_date = data.get("end_date")
                reason = data.get("reason", "")
                result = svc.submit_leave(emp_id, leave_type, start_date, end_date, reason)
                self.send_json(result)
            elif path == "/api/cancel":
                emp_id = int(data.get("employee_id"))
                req_id = int(data.get("request_id"))
                result = svc.cancel_leave(emp_id, req_id)
                self.send_json(result)
            elif path == "/api/approve":
                mgr_id = int(data.get("manager_id"))
                req_id = int(data.get("request_id"))
                result = svc.approve_leave(mgr_id, req_id)
                self.send_json(result)
            elif path == "/api/reject":
                mgr_id = int(data.get("manager_id"))
                req_id = int(data.get("request_id"))
                result = svc.reject_leave(mgr_id, req_id)
                self.send_json(result)
            elif path == "/api/login":
                email = data.get("email")
                password = data.get("password")
                from src.services.auth_service import login_user
                result = login_user(email, password)
                self.send_json(result)
            elif path == "/api/employees/create":
                manager_id = int(data.get("manager_id"))
                name = data.get("name")
                email = data.get("email")
                department = data.get("department")
                role = data.get("role")
                password = data.get("password")
                result = svc.create_employee(manager_id, name, email, department, role, password)
                self.send_json(result)
            elif path == "/api/employees/update":
                manager_id = int(data.get("manager_id"))
                emp_id = int(data.get("employee_id"))
                name = data.get("name")
                email = data.get("email")
                department = data.get("department")
                role = data.get("role")
                password = data.get("password")
                result = svc.update_employee(manager_id, emp_id, name, email, department, role, password)
                self.send_json(result)
            elif path == "/api/employees/delete":
                manager_id = int(data.get("manager_id"))
                emp_id = int(data.get("employee_id"))
                result = svc.delete_employee(manager_id, emp_id)
                self.send_json(result)
            elif path == "/api/change-password":
                emp_id = int(data.get("employee_id"))
                current_pwd = data.get("current_password")
                new_pwd = data.get("new_password")
                result = svc.change_password(emp_id, current_pwd, new_pwd)
                self.send_json(result)
            elif path == "/api/log":
                message = data.get("message")
                print(f"[BROWSER DEBUG] {message}")
                self.send_json({"status": "ok"})
            else:
                self.send_error_json("Not Found", 404)
        except (ValueError, TypeError, KeyError) as e:
            self.send_error_json(f"Bad Request Parameters: {str(e)}", 400)
        except LeaveSystemError as e:
            self.send_error_json(str(e), 400)
        except Exception as e:
            self.send_error_json(str(e), 500)

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_error_json(self, message, status=400):
        self.send_json({"error": message}, status)

    def serve_static_file(self, path):
        # Default to index.html
        if path == "/" or path == "":
            path = "/index.html"
        
        # Prevent directory traversal attacks
        segments = [seg for seg in path.split('/') if seg]
        if '..' in segments:
            self.send_error_json("Access Denied", 403)
            return

        file_path = Path("src/web").joinpath(*segments)
        if not file_path.exists() or not file_path.is_file():
            self.send_response(404)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(b"Not Found")
            return

        # Determine Content-Type
        ext = file_path.suffix.lower()
        content_type = 'text/plain'
        if ext == '.html':
            content_type = 'text/html; charset=utf-8'
        elif ext == '.css':
            content_type = 'text/css; charset=utf-8'
        elif ext == '.js':
            content_type = 'application/javascript; charset=utf-8'
        elif ext == '.json':
            content_type = 'application/json; charset=utf-8'
        elif ext == '.png':
            content_type = 'image/png'
        elif ext == '.jpg' or ext == '.jpeg':
            content_type = 'image/jpeg'
        elif ext == '.svg':
            content_type = 'image/svg+xml'
        elif ext == '.ico':
            content_type = 'image/x-icon'

        self.send_response(200)
        self.send_header('Content-type', content_type)
        self.end_headers()
        with open(file_path, 'rb') as f:
            self.wfile.write(f.read())

def run(port=8080):
    # Make sure DB schema is seeded if not present
    from src.db.schema import init_db
    init_db()

    server_address = ('', port)
    httpd = HTTPServer(server_address, LeaveRequestHandler)
    print(f"Leave System API Server running on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == "__main__":
    import sys
    port = 8080
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run(port)
