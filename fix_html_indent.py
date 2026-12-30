import os
import re

for root, dirs, files in os.walk("app/ui"):
    for file in files:
        if file.endswith(".py"):
            path = os.path.join(root, file)
            with open(path, "r") as f:
                content = f.read()
            
            # Simple approach: since these are triple-quoted strings containing HTML,
            # we can just run textwrap.dedent on the strings themselves.
            # But the strings are embedded in python.
            # Let's replace any 4+ space indentation that is immediately followed by a < tag.
            content = re.sub(r'^\s+(<)', r'\1', content, flags=re.MULTILINE)
            # Also lines closing with > or lines inside html
            # Actually, just stripping ALL leading spaces in the file where the line has HTML inside a multiline string is tricky.
            # The safest regex is: lines with purely HTML or text, just strip leading spaces if they are inside a multiline string.
            # Even safer: just strip leading spaces from ANY line that starts with `<` or `</` or `evidence` etc.
            content = re.sub(r'^\s+<', '<', content, flags=re.MULTILINE)
            content = re.sub(r'^\s+Evidence-driven', 'Evidence-driven', content, flags=re.MULTILINE)
            content = re.sub(r'^\s+Upload a job description', 'Upload a job description', content, flags=re.MULTILINE)
            content = re.sub(r'^\s+Understand candidate–role', 'Understand candidate–role', content, flags=re.MULTILINE)
            content = re.sub(r'^\s+RESUME–JOB<br>INTELLIGENCE', 'RESUME–JOB<br>INTELLIGENCE', content, flags=re.MULTILINE)
            content = re.sub(r'^\s+Candidate intelligence', 'Candidate intelligence', content, flags=re.MULTILINE)
            
            with open(path, "w") as f:
                f.write(content)
