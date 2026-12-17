"""Regenerate the two sample offer letters in tests/samples/.   python tests/make_samples.py"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent / "samples"
OUT.mkdir(exist_ok=True)

SAMPLES = {
    "suspicious_offer_letter": [
        "ABC Tech Pvt. Ltd.", "OFFER LETTER", "Date: 15 Jan 2026", "Dear Rahul Sharma,",
        "Congratulations! You are selected as Software Engineer at ABC Tech Pvt. Ltd.",
        "Salary: Rs. 18,00,000 per annum",
        "Pay a refundable security deposit of Rs. 5,000 within 24 hours.",
        "Contact: abc.hr.recruitment@gmail.com  Phone: 9876543210",
    ],
    "genuine_style_offer_letter": [
        "ABC Tech Pvt. Ltd.", "Offer Letter - 12 Jan 2026", "Dear Rahul Sharma,",
        "We are pleased to offer you the position of Software Engineer.",
        "Annual salary: Rs. 8,00,000 per annum.", "Contact: hr@abctech.com  Website: www.abctech.com",
    ],
}

for name, lines in SAMPLES.items():
    c = canvas.Canvas(str(OUT / f"{name}.pdf"), pagesize=A4)
    y = 780
    for line in lines:
        c.drawString(60, y, line)
        y -= 22
    c.save()
print("wrote", ", ".join(SAMPLES))
