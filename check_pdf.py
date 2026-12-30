import pymupdf
import sys

doc = pymupdf.open("tests/fixtures/demo_eligible_resume.pdf")
text = ""
for page in doc:
    text += page.get_text()

print("Extracted Text:")
print(repr(text))
