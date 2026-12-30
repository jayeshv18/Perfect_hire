with open("app/ui/pages/system_status.py", "r") as f:
    content = f.read()

content = content.replace("escape_html(s['name'])", "escape_html(str(s['name']))")
content = content.replace("escape_html(s['type'])", "escape_html(str(s['type']))")
content = content.replace("escape_html(s['details'])", "escape_html(str(s['details']))")

with open("app/ui/pages/system_status.py", "w") as f:
    f.write(content)
