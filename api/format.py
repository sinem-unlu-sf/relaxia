from http.server import BaseHTTPRequestHandler
import json
import textwrap

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            text = data.get('text', '')
            settings = data.get('settings', {})
            
            # Frame display dimensions (approximate)
            # Frame has a 640x400 pixel display
            max_width = 60  # characters per line
            max_lines = 15  # lines per screen
            
            # Apply text wrapping based on settings
            font_size = settings.get('fontSize', 18)
            
            # Adjust max width based on font size
            if font_size > 24:
                max_width = 40
            elif font_size > 20:
                max_width = 50
            
            # Wrap text to fit display
            wrapped_lines = []
            for paragraph in text.split('\n'):
                if paragraph.strip():
                    wrapped_lines.extend(textwrap.wrap(paragraph, width=max_width))
                else:
                    wrapped_lines.append('')
            
            # Limit to max lines
            if len(wrapped_lines) > max_lines:
                wrapped_lines = wrapped_lines[:max_lines]
            
            formatted_text = '\n'.join(wrapped_lines)
            
            # Create CSS-like formatting string for Frame
            formatting = {
                'text': formatted_text,
                'fontFamily': settings.get('fontFamily', 'Arial'),
                'fontSize': settings.get('fontSize', 18),
                'lineSpacing': settings.get('lineSpacing', 1.5),
                'letterSpacing': settings.get('letterSpacing', 0.12),
                'textColor': settings.get('textColor', '#000000'),
                'backgroundColor': settings.get('backgroundColor', '#FFFACD'),
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {
                'formatted': formatting,
                'success': True
            }
            
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            response = {
                'error': str(e),
                'success': False
            }
            
            self.wfile.write(json.dumps(response).encode())
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
