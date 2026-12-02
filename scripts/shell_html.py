"""Inspect a restricted HTML shell. All offsets refer to the original UTF-8 bytes."""
import json
import re
import sys


# These placements have the same parent in the browser as in the template.
# Exclude HTML contexts with implicit closing tags, inert children or foreign content.
PARENTS = {
    'html': {None}, 'head': {'html'}, 'body': {'html'},
    'meta': {'head'}, 'title': {'head'}, 'link': {'head'}, 'style': {'head'},
    'script': {'body'}, 'header': {'body'}, 'nav': {'header'},
    'section': {'body', 'div'}, 'div': {'body', 'header', 'div', 'section'},
    'button': {'nav', 'div'}, 'h2': {'div'}, 'img': {'div'}, 'p': {'div'},
}
VOID = {'meta', 'link', 'img'}
SPACE = b' \t\r\n'
ATTR = rb'[a-z][a-z0-9-]*(?:="[^"<>&\x00]*")?'
TAG = re.compile(rb'<(/?)([a-z][a-z0-9]*)((?:[ \t\r\n]+' + ATTR + rb')*)[ \t\r\n]*>')
RAW_END = {tag: re.compile(rb'</' + tag.encode() + rb'(?=[\t\n\f\r />])', re.I)
           for tag in ('script', 'style', 'title')}


def inspect(html):
    pos = 0
    stack, structure, elements, parents = [], [], [], {}

    def fail(message):
        line = html.count(b'\n', 0, pos) + 1
        raise ValueError(f'第 {line} 行：{message}')

    doctype = b'<!doctype html>'
    if not html.startswith(doctype):
        fail('请以 <!doctype html> 开始外壳。')
    pos = len(doctype)
    while pos < len(html):
        parent, parent_id = stack[-1] if stack else (None, None)
        if html[pos] != ord('<'):
            end = html.find(b'<', pos)
            if end < 0:
                end = len(html)
            if parent in (None, 'html', 'head') and html[pos:end].strip(SPACE):
                fail('html 和 head 的标签之间只允许空白，请把文字移入 title 或 body。')
            pos = end
            continue
        if html.startswith(b'<!--', pos):
            fail('外壳模板不接受 <!-- 注释，请移除注释并将必需标签写成独立元素。')
        match = TAG.match(html, pos)
        if not match:
            self_closing = re.match(rb'<([a-z][a-z0-9-]*)\s*/>', html[pos:pos + 80])
            if self_closing:
                tag = self_closing[1].decode()
                remedy = '请移除该元素。' if tag not in PARENTS else '请按模板写出完整标签。'
                fail(f'外壳不接受 <{tag}/> 自闭合写法。{remedy}')
            snippet = html[pos:pos + 60].split(b'\n')[0].decode(errors='replace')
            fail(f'{snippet!r} 不是规范标签。请使用小写标签和双引号属性，'
                 '请移除不支持的元素，并为保留的非空元素写出结束标签。')
        closing, name, attributes = match.groups()
        tag = name.decode()
        if closing:
            if attributes or tag != parent:
                fail(f'</{tag}> 与当前元素 <{parent}> 不匹配，请按嵌套顺序显式闭合。')
            stack.pop()
            pos = match.end()
            continue
        if tag not in PARENTS:
            fail(f'外壳不支持 <{tag}>，请移除该元素，将样式放在 head、脚本放在 body 直属位置。')
        if parent not in PARENTS[tag]:
            allowed = "、".join(name or "文档根部" for name in sorted(PARENTS[tag], key=str))
            fail(f'<{tag}> 不能放在 <{parent}> 内，请将它直接放在 {allowed} 中。')
        if tag in ('html', 'head', 'body'):
            structure.append(tag)
        attrs = {}
        for token in re.findall(ATTR, attributes):
            key, sep, value = token.partition(b'=')
            key = key.decode()
            if key in attrs:
                fail(f'<{tag}> 的 {key} 重复，请只保留一个属性。')
            attrs[key] = value[1:-1].decode() if sep else None
        if attrs.get('id'):
            parents[attrs['id']] = parent_id
        end = match.end()
        if tag in ('style', 'script', 'link'):
            asset = dict(tag=tag, attrs=attrs, start=pos, body=end, end=end)
            elements.append(asset)
        if tag in RAW_END:
            # Only an explicit canonical end tag can return the browser to data mode.
            close = RAW_END[tag].search(html, end)
            end_tag = f'</{tag}>'.encode()
            if not close or not html.startswith(end_tag, close.start()):
                fail(f'<{tag}> 缺少规范的结束标签，请在下一个元素前写 </{tag}>。')
            body = html[end:close.start()]
            if tag == 'title' and b'<' in body:
                fail('<title> 中出现标记，请在下一个标签前写 </title>，文字中的 < 写作 &lt;。')
            if tag == 'script' and b'<!--' in body:
                fail('<script> 中的 <!-- 会改变浏览器解析状态，请移除旧式注释或在字符串中转义 <。')
            if tag in ('script', 'style') and re.search(rb'<' + name + rb'(?=[\t\n\f\r />])', body, re.I):
                fail(f'<{tag}> 内出现另一个 <{tag}>，请补齐 </{tag}> 或转义字符串中的 <。')
            pos = close.start() + len(end_tag)
            if tag != 'title':
                asset.update(close=close.start(), end=pos)
        else:
            if tag not in VOID:
                stack.append((tag, attrs.get('id')))
            pos = end
    if stack:
        fail(f'请在文件末尾前闭合 <{stack[-1][0]}>。')
    if structure != ['html', 'head', 'body']:
        fail('请保留一个 html 元素，并依次写一个 head 和一个 body。')
    return dict(elements=elements, parents=parents)


try:
    print(json.dumps(inspect(sys.stdin.buffer.read())))
except ValueError as error:
    sys.exit(str(error))
