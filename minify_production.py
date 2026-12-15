import re
import os
import glob

def minify_css(content):
    content = re.sub(r'/\*[\s\S]*?\*/', '', content)
    content = re.sub(r'\s+', ' ', content)
    content = re.sub(r'\s*([{}:;,])\s*', r'\1', content)
    content = re.sub(r';\}', '}', content)
    return content.strip()

def minify_js(content):
    lines = content.split('\n')
    cleaned = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith('//'):
            cleaned.append(stripped)
    content = ' '.join(cleaned)
    content = re.sub(r'/\*[\s\S]*?\*/', '', content)
    return content

def minify_html(content):
    content = re.sub(r'<!--[\s\S]*?-->', '', content)
    content = re.sub(r'>\s+<', '><', content)
    return content

def remove_python_comments(content):
    lines = content.split('\n')
    cleaned = []
    for line in lines:
        if line.strip() and not line.strip().startswith('#'):
            cleaned.append(line.rstrip())
        elif not line.strip().startswith('#'):
            cleaned.append(line.rstrip())
    return '\n'.join(cleaned)

base_path = r'c:\laragon\www\absensi eskul'

print("Minifying CSS...")
css_file = os.path.join(base_path, 'static', 'css', 'style.css')
with open(css_file, 'r', encoding='utf-8') as f:
    css_content = f.read()
minified_css = minify_css(css_content)
with open(css_file, 'w', encoding='utf-8') as f:
    f.write(minified_css)
print(f"OK Minified: {css_file}")

print("\nMinifying JS...")
for js_file in ['static/js/absen.js', 'static/js/admin.js']:
    full_path = os.path.join(base_path, js_file)
    with open(full_path, 'r', encoding='utf-8') as f:
        js_content = f.read()
    minified_js = minify_js(js_content)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(minified_js)
    print(f"OK Minified: {full_path}")

print("\nRemoving HTML comments...")
for html_file in glob.glob(os.path.join(base_path, 'templates', '*.html')):
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    minified_html = minify_html(html_content)
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(minified_html)
    print(f"OK Cleaned: {html_file}")

print("\nRemoving Python comments...")
for py_file in glob.glob(os.path.join(base_path, '*.py')) + glob.glob(os.path.join(base_path, 'routes', '*.py')):
    if 'minify_production.py' in py_file:
        continue
    with open(py_file, 'r', encoding='utf-8') as f:
        py_content = f.read()
    cleaned_py = remove_python_comments(py_content)
    with open(py_file, 'w', encoding='utf-8') as f:
        f.write(cleaned_py)
    print(f"OK Cleaned: {py_file}")

print("\nProduction optimization complete!")
