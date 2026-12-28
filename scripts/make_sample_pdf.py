"""Create data/handbook.pdf: a made-up company handbook with known answers."""
from fpdf import FPDF

PAGES = [
    ("Working Hours", [
        "Northwind Robotics runs a hybrid schedule. Core hours are 10:00 to 16:00, Monday to Friday, and everyone is expected to be reachable during that window. Outside core hours you may arrange your day as you like.",
        "Employees work from the office on Tuesdays and Thursdays. The other three days may be worked from home. Fully remote contracts need written approval from a department head.",
        "Overtime must be agreed in advance. Approved overtime is returned as time off at one and a half times the hours worked, and it must be used within 90 days.",
    ]),
    ("Leave", [
        "Full-time employees receive 24 days of paid annual leave per calendar year, in addition to public holidays. Up to 5 unused days can be carried into the next year, and they expire on 31 March.",
        "Sick leave is paid in full for up to 12 days per year. A medical certificate is required for any absence longer than 3 consecutive days.",
        "New parents may take 18 weeks of fully paid parental leave. It can be split into two blocks and must be used within 12 months of the birth or adoption.",
    ]),
    ("Expenses and Travel", [
        "Submit expense claims within 30 days of purchase through the finance portal. Receipts are required for any item above 20 dollars. Approved claims are paid with the next salary.",
        "The daily meal allowance while travelling is 60 dollars. Flights shorter than 6 hours must be booked in economy class. Hotels are capped at 180 dollars per night.",
        "Each employee may spend up to 1,200 dollars per year on courses, books and conferences. A manager must approve the purchase before it is made.",
    ]),
    ("Equipment and Security", [
        "Every new employee receives a laptop and one external monitor. Laptops are replaced every 3 years. A home office payment of 400 dollars is available once, after the probation period.",
        "Passwords must have at least 14 characters and be stored in the company password manager. Two-factor authentication is mandatory for email, code repositories and the finance portal.",
        "Report a lost or stolen device to the security team within 4 hours. The team will lock and erase the device remotely.",
    ]),
    ("Joining and Leaving", [
        "The probation period lasts 90 days. During probation either side may end the contract with one week of notice.",
        "After probation the notice period is 30 days for most staff and 60 days for managers. Unused annual leave is paid out with the final salary.",
        "All equipment must be returned on or before the last working day. Access to company systems ends at 18:00 on that day.",
    ]),
]

TRAVEL_LIMITS = [
    ("City", "Hotel per night", "Meals per day"),
    ("London", "240 dollars", "75 dollars"),
    ("Berlin", "190 dollars", "65 dollars"),
    ("Mumbai", "150 dollars", "50 dollars"),
    ("New York", "280 dollars", "85 dollars"),
]

pdf = FPDF()
for title, paragraphs in PAGES:
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    for paragraph in paragraphs:
        pdf.multi_cell(0, 7, paragraph, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

pdf.add_page()
pdf.set_font("Helvetica", "B", 18)
pdf.cell(0, 12, "City Limits", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", size=12)
pdf.multi_cell(0, 7, "These cities have their own limits, which replace the standard ones.", new_x="LMARGIN", new_y="NEXT")
pdf.ln(4)
with pdf.table() as table:
    for cells in TRAVEL_LIMITS:
        row = table.row()
        for cell in cells:
            row.cell(cell)
pdf.ln(4)
pdf.multi_cell(0, 7, "Ask the finance team about any city that is not listed.", new_x="LMARGIN", new_y="NEXT")

pdf.output("data/handbook.pdf")
print("Wrote data/handbook.pdf")
