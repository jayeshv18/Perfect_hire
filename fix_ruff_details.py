import os

with open("app/ui/pages/candidate_details.py", "r") as f:
    content = f.read()

content = content.replace("import logging", "import logging\n\nlogger = logging.getLogger(__name__)")

with open("app/ui/pages/candidate_details.py", "w") as f:
    f.write(content)
