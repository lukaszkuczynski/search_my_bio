"""Print a generated CV to PDF with headless Chrome and check how many A4 pages it takes.

Run from the repository root: python .claude/skills/tailor-cv/check_pages.py exports/cv_<profile>.html
The PDF is written next to the HTML file. Exit code: 0 it fits, 1 it spills over, 2 it could not be checked.
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys

CHROME_CANDIDATES = (
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    'google-chrome',
    'chromium',
)


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def find_chrome():
    for candidate in (os.environ.get('CHROME'),) + CHROME_CANDIDATES:
        if candidate and shutil.which(candidate):
            return shutil.which(candidate)
    fail("Chrome was not found; set the CHROME variable to its executable.")


def count_pages(pdf_path):
    # every page is an object of /Type /Page; /Type /Pages is the node which lists them
    return len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', pdf_path.read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('html', help='generated CV')
    parser.add_argument('--max-pages', type=int, default=2)
    args = parser.parse_args()

    html = pathlib.Path(args.html).resolve()
    if not html.is_file():
        fail("No such file: %s" % html)
    pdf = html.with_suffix('.pdf')
    # an old PDF must not be counted if printing fails
    pdf.unlink(missing_ok=True)
    try:
        subprocess.run(
            [find_chrome(), '--headless', '--disable-gpu', '--no-pdf-header-footer',
             '--print-to-pdf=%s' % pdf, html.as_uri()],
            check=True, capture_output=True, timeout=60,
        )
    except (subprocess.SubprocessError, OSError) as error:
        fail("Printing failed: %s" % error)
    pages = count_pages(pdf) if pdf.is_file() else 0
    if not pages:
        fail("Printing failed: no pages in %s" % pdf)
    fits = pages <= args.max_pages
    print("%s: %d page(s), limit %d - %s" % (pdf, pages, args.max_pages, "fits" if fits else "SPILLS OVER"))
    sys.exit(0 if fits else 1)


if __name__ == '__main__':
    main()
