# usage: ./print-pdf.sh <profile name>
wkhtmltopdf "exports/cv_${1:?profile name is required}.html" out_html.pdf
cp ./out_html.pdf ~/Lukasz_bio.pdf
