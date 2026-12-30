import os
import textwrap

for root, dirs, files in os.walk("app/ui"):
    for file in files:
        if file.endswith(".py"):
            path = os.path.join(root, file)
            with open(path, "r") as f:
                content = f.read()
            
            # Find all st.markdown(""" ... """) and wrap with textwrap.dedent
            # Actually, the simplest is to just remove any line that is purely spaces, and 
            # make sure we don't have >3 spaces of indentation for HTML tags in markdown.
            # Instead of textwrap, let's just use re to strip leading spaces for all HTML lines inside st.markdown.
            import re
            
            # Replace blank lines with spaces to just \n
            content = re.sub(r'\n\s+\n', '\n\n', content)
            
            # Write back
            with open(path, "w") as f:
                f.write(content)
