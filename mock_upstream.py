import sys, json, time
from http.server import BaseHTTPRequestHandler, HTTPServer
name=sys.argv[1]; port=int(sys.argv[2])
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n=int(self.headers.get('Content-Length',0)); body=self.rfile.read(n)
        req=json.loads(body or b'{}')
        if req.get("stream"):
            # SSE: several chat.completion.chunk events, 0.3s apart, so a
            # buffering gateway is easy to tell apart from a streaming one.
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.send_header('Cache-Control','no-cache')
            self.end_headers()
            words=f"hello from upstream {name} streaming now".split()
            for i,word in enumerate(words):
                chunk={"id":"chatcmpl-mock","object":"chat.completion.chunk","model":req.get("model"),"choices":[{"index":0,"delta":{"content":word+" "},"finish_reason":None}]}
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode()); self.wfile.flush()
                time.sleep(0.3)
            final={"id":"chatcmpl-mock","object":"chat.completion.chunk","model":req.get("model"),"choices":[{"index":0,"delta":{},"finish_reason":"stop"}],"usage":{"prompt_tokens":3,"completion_tokens":4,"total_tokens":7}}
            self.wfile.write(f"data: {json.dumps(final)}\n\n".encode()); self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush()
            return
        out={"id":"chatcmpl-mock","object":"chat.completion","model":req.get("model"),"choices":[{"index":0,"message":{"role":"assistant","content":f"hello from upstream {name}"},"finish_reason":"stop"}],"usage":{"prompt_tokens":3,"completion_tokens":4,"total_tokens":7}}
        data=json.dumps(out).encode()
        self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self,*a): pass
HTTPServer(('127.0.0.1',port),H).serve_forever()
