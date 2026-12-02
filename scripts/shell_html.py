"""Read active shell elements without matching markup inside comments or raw text."""
from html.parser import HTMLParser
import json
import sys


class ShellHTML(HTMLParser):
    CDATA_CONTENT_ELEMENTS = ('script', 'style', 'textarea', 'title', 'xmp', 'iframe',
                              'noembed', 'noframes', 'noscript')
    VOID = set('area base br col embed hr img input link meta param source track wbr'.split())

    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.lines = [0]
        self.stack = []
        self.assets = []
        self.parents = {}
        # Offsets are bytes so Node can slice the original UTF-8 document.
        self.html = html
        self.chars = [0]
        self.text = html.split('\n')
        for line in self.text:
            self.chars.append(self.chars[-1] + len(line) + 1)
            self.lines.append(self.lines[-1] + len(line.encode()) + 1)
        self.feed(html)
        self.close()

    def byte_offset(self):
        line, col = self.getpos()
        return self.lines[line - 1] + len(self.text[line - 1][:col].encode())

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        parent = self.stack[-1] if self.stack else None
        inert = (parent and parent[2]) or tag in ('template', 'svg', 'math')
        asset = None
        if not inert:
            if attrs.get('id'):
                self.parents[attrs['id']] = parent[1] if parent else None
            if tag in ('script', 'style', 'link'):
                start = self.byte_offset()
                end = start + len(self.get_starttag_text().encode())
                asset = dict(tag=tag, attrs=attrs, start=start, body=end, end=end)
                self.assets.append(asset)
        if tag not in self.VOID:
            self.stack.append((tag, attrs.get('id'), inert, asset))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            name, _, _, asset = self.stack[i]
            if name == tag:
                if asset is not None:
                    start = self.byte_offset()
                    asset['close'] = start
                    line, col = self.getpos()
                    pos = self.chars[line - 1] + col
                    end = self.html.index('>', pos) + 1
                    asset['end'] = start + len(self.html[pos:end].encode())
                del self.stack[i:]
                return


page = ShellHTML(sys.stdin.buffer.read().decode('utf-8'))
print(json.dumps(dict(elements=page.assets, parents=page.parents)))
