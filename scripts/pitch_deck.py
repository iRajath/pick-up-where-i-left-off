"""Generate the submission PDF. Run with a Python environment that has ReportLab."""
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

OUT = Path(__file__).resolve().parents[1] / "output" / "pdf" / "pick-up-pitch.pdf"
WIDTH, HEIGHT = 960, 540
PAPER = "#f7f5ef"
INK = "#191b16"
GREEN = "#244532"
LIME = "#e3efc5"
MUTED = "#52604f"

OUT.parent.mkdir(parents=True, exist_ok=True)
pdf = canvas.Canvas(str(OUT), pagesize=(WIDTH, HEIGHT))
pdf.setTitle("Pick Up Where I Left Off — Round 2 Pitch")
pdf.setAuthor("Team Nodium")


def text(x, top, width, content, size=22, color=INK, bold=False):
    style = ParagraphStyle(
        "slide",
        fontName="Helvetica-Bold" if bold else "Helvetica",
        fontSize=size,
        leading=size * 1.2,
        textColor=HexColor(color),
    )
    block = Paragraph(content, style)
    _, height = block.wrap(width, 500)
    block.drawOn(pdf, x, HEIGHT - top - height)
    return top + height


def page(number, title=None):
    pdf.setFillColor(HexColor(PAPER))
    pdf.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
    text(58, 32, 840, "INDIA RUNS ON VOICE  /  INCLUSIVE EDUCATION", 13, MUTED, True)
    pdf.setStrokeColor(HexColor("#d9ddce"))
    pdf.line(58, 53, 902, 53)
    text(58, 503, 400, "PICK UP WHERE I LEFT OFF  /  TEAM NODIUM", 11, MUTED, True)
    text(875, 503, 36, f"{number:02d}", 11, MUTED, True)
    if title:
        text(58, 82, 835, title, 40, INK, True)


page(1)
pdf.setFillColor(HexColor(LIME))
pdf.rect(655, 92, 247, 352, fill=1, stroke=0)
text(58, 115, 580, "Pick Up Where<br/>I Left Off", 67, INK, True)
text(58, 302, 524, "A voice handoff to yourself before class. A clear next step when you return.", 25, GREEN)
text(683, 130, 190, "BEFORE CLASS", 13, GREEN, True)
text(683, 157, 186, "“Tomorrow, test Meera’s name first.”", 23, INK, True)
text(683, 271, 190, "AFTER CLASS", 13, GREEN, True)
text(683, 298, 186, "“Where did I leave off on Attendance App?”", 23, INK, True)
pdf.showPage()

page(2, "An interruption can erase the next step")
text(58, 155, 810, "Students who code between classes often return to an unfinished project and have to reconstruct what they tried, what failed and where to resume.", 24)
for x, label, content in [
    (58, "1. Speak before leaving", "Record a short note in your own words. Include the project and the next thing to try."),
    (350, "2. Review and save", "Confirm the project, current status and suggested next action. Keep the original audio."),
    (644, "3. Ask on return", "Name the project aloud. Hear the saved next action and replay the original if needed."),
]:
    text(x, 276, 246, label, 19, GREEN, True)
    text(x, 315, 246, content, 18)
text(58, 456, 835, 'Problem evidence: <link href="https://chrisparnin.me/pdf/parnin-sqj11.pdf" color="#244532">Parnin &amp; Rugaber’s research on programming interruptions</link> and <link href="https://www.reddit.com/r/developersIndia/comments/1vksfls/" color="#244532">developer accounts in India</link>.', 12, MUTED)
pdf.showPage()

page(3, "Start with campus coding clubs")
text(58, 156, 775, "Our first users are Indian college students who build course or side projects in short sessions, especially students who already use notes or voice memos to remember where they stopped.", 24)
text(58, 286, 790, "1,500 students", 62, GREEN, True)
text(61, 374, 825, "Illustrative reach across 30 clubs × 50 active project builders per club. This is a planning estimate. We’ll replace both assumptions with observed reach from the pilot.", 20)
pdf.showPage()

page(4, "Speech runs without a paid API key")
for top, title, content in [
    (156, "Voice input and output", "The browser records audio. Faster Whisper base transcribes in the Docker container. An explicit cue such as “tomorrow” suggests the next step. eSpeak NG reads the confirmed action."),
    (261, "Cost and availability", "The first build downloads about 148 MB of model weights. After that, transcription uses the machine’s CPU. Built images keep working if the host is down. If builds are blocked, mirror the pinned snapshot."),
    (370, "Recovery when speech fails", "Review names and actions before saving. If readback is unavailable, the next action stays visible and the original clip still plays. A sample clip is available without a microphone."),
]:
    text(58, top, 225, title, 17, GREEN, True)
    text(295, top, 600, content, 18)
pdf.showPage()

page(5, "Pilot the handoff between real classes")
for x, title, content in [
    (58, "Recruit", "Invite 20 students from two campus coding clubs. Have each use the app on a real project across several sessions."),
    (350, "Measure", "Compare time to recover the correct next action with each student’s usual notes. Track which students return for another handoff."),
    (644, "Grow", "Share the working demo and setup guide with nearby clubs. Expand the pilot after students show faster recall and repeat use."),
]:
    text(x, 171, 242, title, 29, GREEN, True)
    text(x, 223, 248, content, 18)
text(58, 408, 840, "Track recognition errors on project names and code terms before expanding language support.", 20, MUTED)
pdf.showPage()
pdf.save()
print(OUT)
