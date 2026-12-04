from pypdf import PdfReader, PdfWriter

# -----------------------------
# تنظیمات
# -----------------------------

input_pdf = "3.pdf"
output_pdf = "o3.pdf"

# شماره اسلایدهایی که می‌خواهیم حذف شوند
# شماره‌گذاری از 1 شروع می‌شود
pages_to_delete = []


# -----------------------------
# خواندن PDF
# -----------------------------

reader = PdfReader(input_pdf)
writer = PdfWriter()

total_pages = len(reader.pages)

# تبدیل شماره‌گذاری از 1-based به 0-based
pages_to_delete = {page - 1 for page in pages_to_delete}


# -----------------------------
# اضافه کردن صفحات باقی‌مانده
# -----------------------------

for page_number, page in enumerate(reader.pages):

    if page_number not in pages_to_delete:
        writer.add_page(page)


# -----------------------------
# ذخیره PDF جدید
# -----------------------------

with open(output_pdf, "wb") as output_file:
    writer.write(output_file)


print("done")
