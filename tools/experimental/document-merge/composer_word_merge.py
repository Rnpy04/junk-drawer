import os
import glob
from docx import Document
from docxcompose.composer import Composer

def merge_all_docx_in_folder(output_filename="merged_final.docx", folder_path="."):
    """
    تمام فایل‌های .docx در یک پوشه را پیدا کرده و به هم می‌چسباند.

    Args:
        output_filename (str): نام فایل خروجی
        folder_path (str): مسیر پوشه‌ای که فایل‌های Word در آن قرار دارند (پیش‌فرض: پوشه‌ی جاری)
    """
    # پیدا کردن همه فایل‌های .docx در پوشه (به جز فایل خروجی که ممکن است قبلاً ساخته شده باشد)
    docx_files = glob.glob(os.path.join(folder_path, "*.docx"))

    # حذف فایل خروجی از لیست (اگر وجود داشته باشد تا دوباره مرج نشود)
    docx_files = [f for f in docx_files if not f.endswith(output_filename)]

    if not docx_files:
        print("هیچ فایل Word ای در این پوشه پیدا نشد!")
        return

    # مرتب‌سازی بر اساس نام فایل (می‌توانید بر اساس تاریخ تغییر هم مرتب کنید)
    docx_files.sort()

    print(f"تعداد فایل‌های پیدا شده: {len(docx_files)}")
    print("فایل‌ها به ترتیب زیر مرج می‌شوند:")
    for f in docx_files:
        print(f"  - {os.path.basename(f)}")

    try:
        # باز کردن اولین فایل به عنوان پایه
        first_doc = Document(docx_files[0])
        composer = Composer(first_doc)

        # اضافه کردن بقیه فایل‌ها
        for file_path in docx_files[1:]:
            doc = Document(file_path)
            composer.append(doc)
            print(f"فایل {os.path.basename(file_path)} اضافه شد.")

        # ذخیره خروجی
        output_path = os.path.join(folder_path, output_filename)
        composer.save(output_path)
        print(f"\n✅ مرج با موفقیت انجام شد! فایل نهایی: {output_path}")

    except Exception as e:
        print(f"❌ خطا در حین مرج کردن: {e}")

# استفاده: فقط کافی است این تابع را صدا بزنید
merge_all_docx_in_folder()
