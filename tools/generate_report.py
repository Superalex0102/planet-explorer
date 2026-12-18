"""Generate the assignment report from the recorded deployment evidence."""

import argparse
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "planet-explorer-report.pdf"
W, H = A4
INK = colors.HexColor("#142337")
MUTED = colors.HexColor("#526477")
TEAL = colors.HexColor("#087b70")
PALE = colors.HexColor("#eaf5f2")
LINE = colors.HexColor("#d5dfe6")
PAPER = colors.HexColor("#f5f8fa")
WHITE = colors.white


def box(c, x, top, width, height, fill, stroke=None, radius=8):
    c.setFillColor(fill)
    if stroke:
        c.setStrokeColor(stroke)
    c.roundRect(x, H - top - height, width, height, radius, fill=1, stroke=int(stroke is not None))


def text(c, x, top, value, size=11, font="Helvetica", color=INK):
    c.setFillColor(color)
    c.setFont(font, size)
    c.drawString(x, H - top - size, value)


def paragraph(c, x, top, value, width, size=11, leading=16, color=MUTED, font="Helvetica"):
    for line in simpleSplit(value, font, size, width):
        text(c, x, top, line, size, font, color)
        top += leading
    return top


def header(c, page):
    c.setFillColor(INK)
    c.rect(0, H - 46, W, 46, fill=1, stroke=0)
    text(c, 42, 15, "PLANET EXPLORER", 11, "Helvetica-Bold", WHITE)
    text(c, 365, 16, "CLOUD COMPUTING PROJECT", 9, "Helvetica", colors.HexColor("#a8e7db"))
    c.setStrokeColor(LINE)
    c.line(42, 40, W - 42, 40)
    text(c, 42, H - 30, f"Docker Swarm  |  {date.today():%d %B %Y}", 9, "Helvetica", MUTED)
    text(c, W - 67, H - 30, f"{page} / 2", 9, "Helvetica", MUTED)


def arrow(c, x1, x2, top):
    y = H - top
    c.setStrokeColor(TEAL)
    c.setLineWidth(1.3)
    c.line(x1, y, x2, y)
    c.line(x2 - 5, y + 3, x2, y)
    c.line(x2 - 5, y - 3, x2, y)


def page_one(c):
    header(c, 1)
    text(c, 42, 72, "Project overview", 28, "Helvetica-Bold")
    paragraph(c, 42, 118, "Planet Explorer is a web field guide to the eight planets. Visitors can read facts, compare basic measurements and save favorite planets in a shared collection.", 510, 12, 18)
    text(c, 42, 204, "Architecture", 18, "Helvetica-Bold")
    paragraph(c, 42, 234, "Three cooperating Swarm services communicate over overlay networks. Only the frontend publishes a host port.", 510)

    for x, name, role in [(42, "Frontend", "Nginx · port 80"), (224, "Backend", "Node.js · 2 replicas"), (406, "Database", "PostgreSQL 17")]:
        box(c, x, 286, 145, 75, PALE, LINE)
        text(c, x + 12, 301, name, 15, "Helvetica-Bold", TEAL)
        text(c, x + 12, 329, role, 10, "Helvetica", MUTED)
    arrow(c, 189, 221, 323)
    arrow(c, 371, 403, 323)
    text(c, 180, 369, "edge", 9, "Helvetica", MUTED)
    text(c, 357, 369, "data", 9, "Helvetica", MUTED)
    paragraph(c, 42, 398, "The database uses a named volume on the node labeled planet_data=true. The API reads its password from a Docker secret and initializes the catalog under a database lock.", 510)

    text(c, 42, 473, "Service roles", 18, "Helvetica-Bold")
    roles = [
        ("Frontend", "Serves the responsive catalog and proxies /api/ to the backend by service name."),
        ("Backend", "Provides planet data and bookmark endpoints. Two stateless replicas handle requests."),
        ("Database", "Stores the catalog and bookmarks in PostgreSQL. The data network is internal.")
    ]
    top = 508
    for label, description in roles:
        box(c, 42, top, 511, 64, PAPER, LINE)
        text(c, 55, top + 13, label, 11, "Helvetica-Bold", TEAL)
        paragraph(c, 150, top + 13, description, 390, 10.5, 15)
        top += 74
    text(c, 42, 753, "Planet facts", 11, "Helvetica-Bold")
    paragraph(c, 118, 753, "Based on NASA's planet guide. Artwork is an original illustration.", 430, 10, 14)
    c.linkURL("https://science.nasa.gov/solar-system/planets/", (42, H-769, 110, H-750), relative=0)
    c.showPage()


def page_two(c, public_url):
    header(c, 2)
    text(c, 42, 72, "Deployment and checks", 27, "Helvetica-Bold")
    paragraph(c, 42, 117, "The images were built and pushed to a local registry. The stack was deployed on Docker Desktop with one Swarm manager.", 510, 12, 18)
    text(c, 42, 179, "Observed service state", 17, "Helvetica-Bold")
    box(c, 42, 210, 511, 84, INK)
    for i, line in enumerate(["docker stack services planet-explorer", "backend    2/2   localhost:5000/planet-explorer-backend:1.0.2",
                              "db         1/1   postgres:17.5-alpine", "frontend   1/1   port 8080 -> 80"]):
        text(c, 55, 221 + i * 16, line, 9.5, "Courier", WHITE)
    text(c, 42, 318, "Verification results", 17, "Helvetica-Bold")
    checks = [
        ("Function", "Saved Mercury in the browser and retrieved it from Saved planets."),
        ("Scaling", "Increased the backend from 2 to 3 replicas. Swarm reported 3/3, then the service was restored to 2."),
        ("Recovery", "Stopped an API task. Swarm created a replacement for the same service slot."),
        ("Persistence", "Saved Saturn, stopped the database task and read saved: true after its replacement started."),
        ("Public URL", "The Cloudflare URL returned HTTP 200 from the host. Its API returned eight planets.")
    ]
    top = 348
    for label, description in checks:
        c.setStrokeColor(LINE)
        c.line(42, H - top, 553, H - top)
        text(c, 45, top + 10, label, 11, "Helvetica-Bold", TEAL)
        paragraph(c, 150, top + 10, description, 390, 10.5, 15)
        top += 61
    box(c, 42, 667, 511, 90, PALE, LINE)
    text(c, 55, 679, "Demonstration limits", 12, "Helvetica-Bold", TEAL)
    paragraph(c, 55, 702, "This was a single-node task recovery test. A separate mobile network was not tested. The Quick Tunnel URL is temporary and changes on restart.", 482, 10.5, 15)
    text(c, 42, 776, "Recorded URL", 10, "Helvetica-Bold")
    text(c, 130, 776, public_url, 9, "Helvetica", TEAL)
    c.linkURL(public_url, (130, H-789, W-42, H-774), relative=0)
    c.showPage()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-url", required=True, help="Current verified HTTPS tunnel URL")
    args = parser.parse_args()
    parsed = urlparse(args.public_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.query or parsed.fragment:
        parser.error("--public-url must be a plain HTTPS URL")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document = canvas.Canvas(str(OUTPUT), pagesize=A4)
    document.setTitle("Planet Explorer - Docker Swarm Project Report")
    document.setAuthor("Planet Explorer")
    page_one(document)
    page_two(document, args.public_url)
    document.save()
    print(OUTPUT)
