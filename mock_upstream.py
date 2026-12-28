import sys, json
from http.server import BaseHTTPRequestHandler, HTTPServer
name=sys.argv[1]; port=int(sys.argv[2])
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n=int(self.headers.get('Content-Length',0)); body=self.rfile.read(n)
        req=json.loads(body or b'{}')
        out={"id":"chatcmpl-mock","object":"chat.completion","model":req.get("model"),"choices":[{"index":0,"message":{"role":"assistant","content":f"hello from upstream {name}"},"finish_reason":"stop"}],"usage":{"prompt_tokens":3,"completion_tokens":4,"total_tokens":7}}
        data=json.dumps(out).encode()
        self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self,*a): pass
HTTPServer(('127.0.0.1',port),H).serve_forever()
