"""Turns on automatic hyphenation in paper_draft_v4.docx (justified two-column text needs it).

Edits word/settings.xml only: inserts autoHyphenation, a limit of two consecutive hyphenated
lines and no hyphenation of capitals, in schema order right after w:defaultTabStop.
Run after build_docx.js:  python postprocess.py
"""
import os
import re
import shutil
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(HERE, "paper_draft_v4.docx")
HYPH = ('<w:autoHyphenation w:val="true"/><w:consecutiveHyphenLimit w:val="2"/>'
        '<w:doNotHyphenateCaps w:val="true"/>')

with zipfile.ZipFile(DOCX) as zin:
    items = [(i, zin.read(i.filename)) for i in zin.infolist() if not i.filename.endswith("/")]

out = []
for info, data in items:
    if info.filename == "word/settings.xml":
        s = data.decode("utf-8")
        if "autoHyphenation" not in s:
            m = re.search(r"<w:defaultTabStop[^>]*/>", s)
            if not m:  # newer docx versions omit it: add Word's default (720) in schema order, after w:displayBackgroundShape
                b = re.search(r"<w:displayBackgroundShape/>", s)
                assert b, "neither w:defaultTabStop nor w:displayBackgroundShape found in settings.xml"
                s = s[: b.end()] + '<w:defaultTabStop w:val="720"/>' + s[b.end():]
                m = re.search(r"<w:defaultTabStop[^>]*/>", s)
            s = s[: m.end()] + HYPH + s[m.end():]
        data = s.encode("utf-8")
    out.append((info, data))

fd, tmp = tempfile.mkstemp(suffix=".docx", dir=HERE)
os.close(fd)
try:
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, data in out:
            zout.writestr(info.filename, data)
    os.replace(tmp, DOCX)  # fails cleanly if the .docx is open in Word
finally:
    if os.path.exists(tmp):
        os.remove(tmp)
print("hyphenation on:", DOCX)
