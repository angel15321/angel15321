"""Generate the Hidalgo Two LLC security deposit return statement
(itemized deductions, A.R.S. 33-1321) and a landlord-only guide.

Usage:  python3 lease/build_deposit.py
Output: lease/Deposit_Return_Statement.pdf          (fillable on screen)
        lease/Deposit_Return_Statement_PRINT.pdf    (print and fill by hand)
        lease/Deposit_Return_Guide_Landlord.pdf     (internal - do not send)
"""
import io
import os
import sys

# Deposit forms are for the other property, owned by a different LLC.
# No address or phone is printed: those are written in by hand each time.
DEP_COMPANY = "HIDALGO PROPERTY MANAGEMENT"
DEP_COMPANY_NAME = "Hidalgo Property Management"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lease import (  # noqa: E402
    ACCENT, BODY, BODY_SMALL, BULLET,
    LM, OUT_DIR, PAGE_W, TEXT_W, Doc, HexColor, Paragraph, black,
)


def title(d, text, sub=None):
    c = d.c
    c.setFont("Helvetica-Bold", 15)
    c.setFillColor(ACCENT)
    c.drawCentredString(PAGE_W / 2, d.y - 14, text)
    c.setFillColor(black)
    d.y -= 22
    if sub:
        c.setFont("Helvetica", 9)
        c.drawCentredString(PAGE_W / 2, d.y - 8, sub)
        d.y -= 16


def money_line(d, label, base, bold=False, indent=0):
    """Label on the left, $ amount field right-aligned."""
    d.ensure(17)
    c = d.c
    y = d.y - 13
    c.setFont("Helvetica-Bold" if bold else "Helvetica", 9)
    c.drawString(LM + indent, y + 3, label)
    x = LM + TEXT_W - 100
    c.drawString(x - 9, y + 3, "$")
    d.text_field(d.name(base), x, y, 100, 13)
    d.y -= 17


def statement(d: Doc):
    c = d.c
    title(d, "SECURITY DEPOSIT RETURN — ITEMIZED STATEMENT",
          "Arizona Residential Landlord and Tenant Act, A.R.S. § 33-1321")

    d.para(f"<b>From:</b> {DEP_COMPANY_NAME}", after=4)
    d.row([("Return mailing address:", "ll_addr", None)])
    d.row([("Phone:", "ll_phone", 150), ("Email:", "ll_email", None)])
    d.row([("Date of this statement:", "st_date", 110)])

    d.section("1. Tenant and Property")
    d.row([("Tenant(s):", "ten_names", None)])
    d.row([("Forwarding address:", "fwd_addr", None)])
    d.row([("Property address:", "prop_addr", None)])
    d.row([("Lease start:", "lease_start", 90), ("Lease end:", "lease_end", 90),
           ("Move-out date (possession returned):", "moveout", None)])
    d.row([("Keys / openers returned on:", "keys_date", 90),
           ("Move-out inspection date:", "insp_date", None)])
    d.row([("Tenant present at move-out inspection:", None, None), ("[]", "present", "Yes"),
           ("[]", "present", "No")])

    d.section("2. Refundable Deposits Held")
    money_line(d, "Security deposit", "dep_sec")
    money_line(d, "Pet deposit", "dep_pet")
    money_line(d, "Cleaning deposit", "dep_clean")
    money_line(d, "Other refundable deposit / interest (if any)", "dep_other")
    money_line(d, "A.  TOTAL DEPOSITS HELD", "dep_total", bold=True)
    d.para("Non-refundable fees paid at move-in (as stated in the Lease) are not deposits and are "
           "not included above.", BODY_SMALL, after=2)

    d.section("3. Deductions")
    d.para("Deductions are only for unpaid rent and charges owed under the Lease and for damage "
           "beyond <b>normal wear and tear</b>. Repair charges are described below; supporting "
           "photos, receipts, or estimates are attached as checked in Section 5.", after=5)
    d.para("<b>Unpaid amounts</b>", after=1)
    money_line(d, "Unpaid rent — period:", "ded_rent", indent=0)
    # small field for period next to the label
    c.setFont("Helvetica", 9)
    d.text_field(d.name("ded_rent_period"), LM + 120, d.y + 4, 200, 13)
    money_line(d, "Late fees / returned payment fees owed", "ded_late")
    money_line(d, "Unpaid utilities (Tenant’s responsibility under the Lease)", "ded_util")
    money_line(d, "Lost or unreturned keys, garage openers, mailbox keys", "ded_keys")

    d.para("<b>Cleaning and damage beyond normal wear and tear</b> (describe what, where, and why):",
           after=3)
    # table
    cols = (22, TEXT_W - 22 - 110, 110)
    d.ensure(18)
    c.setFillColor(HexColor("#dfe6f0"))
    c.rect(LM, d.y - 14, TEXT_W, 14, stroke=0, fill=1)
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(LM + 4, d.y - 10, "#")
    c.drawString(LM + cols[0] + 2, d.y - 10,
                 "Item / location / description of damage or cleaning needed")
    c.drawString(LM + cols[0] + cols[1] + 2, d.y - 10, "Amount $")
    d.y -= 18
    for i in range(1, 9):
        d.ensure(19)
        y = d.y - 14
        c.setFont("Helvetica", 8.5)
        c.drawString(LM + 4, y + 3, str(i))
        d.text_field(d.name("dmg_desc"), LM + cols[0], y, cols[1] - 8, 14, size=8)
        d.text_field(d.name("dmg_amt"), LM + cols[0] + cols[1], y, cols[2], 14, size=8)
        d.y -= 19
    d.row([("More items on attached page:", None, None), ("[]", "cont", "Yes"),
           ("[]", "cont", "No")], after=4)
    money_line(d, "B.  TOTAL DEDUCTIONS", "ded_total", bold=True)

    d.section("4. Amount Due")
    money_line(d, "A.  Total deposits held", "sum_a")
    money_line(d, "B.  Less total deductions", "sum_b")
    money_line(d, "BALANCE  (A minus B)", "sum_bal", bold=True)
    d.space(2)
    d.row([("[]", "res", "REFUND DUE TO TENANT of $"), ("", "refund_amt", 100)], after=3)
    d.row([("Sent by:", None, 60), ("[]", "refund_how", "Check #"), ("", "check_no", 90),
           ("[]", "refund_how", "Other:"), ("", "refund_other", None)], x0=LM + 24)
    d.row([("[]", "res", "AMOUNT OWED BY TENANT of $"), ("", "owed_amt", 100)], after=3)
    d.row([("Please pay by (date):", "owed_due", 100), ("to Landlord at the return address above.", None, None)],
          x0=LM + 24)
    d.para("If deductions are more than the deposits, the balance is owed by Tenant under the Lease. "
           "Questions or disagreements about this statement should be sent to Landlord in writing at "
           "the return mailing address above.", BODY_SMALL, after=2)

    d.section("5. Supporting Documents Attached")
    d.row([("[]", "att", "Move-In / Move-Out Condition Form"), ("[]", "att", "Move-out photos"),
           ("[]", "att", "Receipts / invoices"), ("[]", "att", "Repair estimates")])
    d.row([("[]", "att", "Rent / payment ledger"), ("[]", "att", "Utility bills"),
           ("[]", "att", "Other:"), ("", "att_other", None)])

    d.section("6. Delivery")
    d.row([("Sent on (date):", "sent_date", 90), ("[]", "sent", "First-class mail"),
           ("[]", "sent", "Certified mail #"), ("", "cert_no", None)])
    d.row([("[]", "sent", "Hand delivered"), ("[]", "sent", "Email (if Tenant agreed):"),
           ("", "sent_email", None)])
    d.space(2)
    d.signature_block("Landlord / Authorized Agent of " + DEP_COMPANY_NAME, "sig_l")
    d.para("<b>Tenant receipt</b> (only if delivered in person) — signing confirms receipt, not "
           "agreement:", BODY_SMALL, after=0)
    d.signature_block("Tenant", "sig_t")


def guide(d: Doc):
    title(d, "DEPOSIT RETURN GUIDE — LANDLORD USE ONLY",
          "Internal. Do not send this page to the tenant.")

    d.section("Deadline: 14 business days")
    d.para("Under A.R.S. § 33-1321(D), after the tenancy ends, the tenant returns possession, and "
           "the tenant asks for the deposit (giving a forwarding address counts), you must send the "
           "itemized statement and any refund within <b>14 days, not counting Saturdays, Sundays, or "
           "legal holidays</b>. Mail it to the forwarding address (or last known address).")
    d.para("<b>Why it matters:</b> if a court finds the deposit was wrongfully withheld, the tenant can "
           "recover the amount withheld <b>plus damages equal to twice the amount wrongfully withheld</b> (A.R.S. "
           "§ 33-1321(E)). Send it on time, itemize every charge, and keep proof of mailing "
           "(certified mail is best).")

    d.section("Wear and tear vs. damage")
    d.para("You may <b>not</b> charge for normal wear and tear — the natural aging of the home from "
           "ordinary living. You <b>may</b> charge for damage, neglect, and excess dirt.")
    rows = [
        ("Normal wear and tear (do NOT charge)", "Damage (OK to charge)"),
        ("Small nail holes from pictures (Lease allows them)", "Large holes, anchors, TV-mount holes, doorknob holes"),
        ("Light scuffs; paint faded by sun", "Unapproved paint colors, marker/crayon, smoke stains"),
        ("Carpet worn in walkways", "Carpet burns, rips, pet urine, large stains"),
        ("Minor scratches on floors", "Deep gouges, water damage from neglect"),
        ("Loose door handle or worn grout", "Broken doors, blinds, screens, windows, fixtures"),
        ("Light dust after a normal clean", "Trash left behind, dirty appliances, grease buildup"),
        ("Yard that is merely dry or seasonal", "Junk/debris in yard, oil stains on driveway"),
    ]
    c = d.c
    colw = TEXT_W / 2
    for i, (a, b) in enumerate(rows):
        pa = Paragraph(("<b>%s</b>" % a) if i == 0 else a, BODY_SMALL)
        pb = Paragraph(("<b>%s</b>" % b) if i == 0 else b, BODY_SMALL)
        ha = pa.wrap(colw - 8, 200)[1]
        hb = pb.wrap(colw - 8, 200)[1]
        h = max(ha, hb) + 6
        d.ensure(h)
        if i == 0:
            c.setFillColor(HexColor("#dfe6f0"))
            c.rect(LM, d.y - h, TEXT_W, h, stroke=0, fill=1)
            c.setFillColor(black)
        c.setStrokeColor(HexColor("#c9d2de"))
        c.setLineWidth(0.4)
        c.line(LM, d.y - h, LM + TEXT_W, d.y - h)
        pa.drawOn(c, LM + 4, d.y - 3 - ha)
        pb.drawOn(c, LM + colw + 4, d.y - 3 - hb)
        d.y -= h
    d.space(6)

    d.section("How to price charges")
    for t in [
        "<b>Use real costs.</b> Charge what the repair actually cost (receipt or invoice) or a fair "
        "written estimate. Your own labor at a reasonable hourly rate is OK — write down hours.",
        "<b>Prorate by age.</b> Paint, carpet, and flooring wear out over time. If carpet with a "
        "~8-year life was 4 years old and the tenant ruined it, charge about half the replacement "
        "cost, not all of it. Your recent renovation helps here — keep the dates and receipts.",
        "<b>No double-charging.</b> Don’t charge a cleaning fee from the deposit for work already "
        "covered by a non-refundable cleaning fee paid at move-in.",
        "<b>Be specific.</b> “Damage — $400” is weak. “Bedroom 2: 3 holes in wall "
        "from TV mount, patch and repaint one wall — $185 (invoice attached)” is strong.",
    ]:
        d.para("• " + t, BULLET, after=3)

    d.section("Step by step")
    for i, t in enumerate([
        "Do the move-out inspection; offer the tenant the chance to attend (Lease Section 20).",
        "Fill in the move-out column of the Move-In / Move-Out form (Lease Attachment B) and take "
        "dated photos/video of every room, matching the move-in photos.",
        "Get the tenant’s forwarding address in writing. Mark the date — the 14-business-day "
        "clock is running.",
        "Collect receipts/estimates; check the rent ledger and utility bills for unpaid amounts.",
        "Complete the Deposit Return Statement; double-check the math (A minus B).",
        "Mail the statement + refund check + copies of supporting documents (certified mail "
        "recommended). Keep copies of everything for at least 2 years.",
        "If the tenant owes a balance and does not pay, you may pursue it in small claims "
        "(Justice Court) or collections — keep this file as your evidence.",
    ], 1):
        d.para(f"{i}.&nbsp; {t}", BULLET, after=2)
    d.space(4)
    d.para("<i>General guidance based on the Arizona Residential Landlord and Tenant Act; not legal "
           "advice. For disputes or large amounts, consult an Arizona landlord-tenant attorney.</i>",
           BODY_SMALL)


def build(path, fn, doc_title, printable=False):
    def render(stream, total):
        d = Doc(stream, doc_title, total_pages=total, footer=False, printable=printable,
                company=DEP_COMPANY)
        fn(d)
        d.finish()
        return d.page

    pages = render(io.BytesIO(), None)
    with open(path, "wb") as f:
        render(f, pages)
    return pages


if __name__ == "__main__":
    t = "Security Deposit Return Statement"
    print("statement:", build(os.path.join(OUT_DIR, "Deposit_Return_Statement.pdf"), statement, t))
    print("statement print:", build(os.path.join(OUT_DIR, "Deposit_Return_Statement_PRINT.pdf"),
                                    statement, t, printable=True))
    print("guide:", build(os.path.join(OUT_DIR, "Deposit_Return_Guide_Landlord.pdf"), guide,
                          "Deposit Return Guide (internal)", printable=True))
