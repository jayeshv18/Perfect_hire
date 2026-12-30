with open("app/ui/streamlit_app.py", "r") as f:
    content = f.read()

content = content.replace("position: absolute; bottom: 0;", "margin-top: 3rem;")

with open("app/ui/streamlit_app.py", "w") as f:
    f.write(content)
