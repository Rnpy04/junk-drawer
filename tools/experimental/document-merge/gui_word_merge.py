import os
from docx import Document
import tkinter as tk
from tkinter import filedialog

def select_folder():
    """باز کردن پنجره برای انتخاب پوشه"""
    root = tk.Tk()
    root.withdraw()  # مخفی کردن پنجره اصلی
    folder_path = filedialog.askdirectory(title="پوشه‌ای که فایل‌های Word توش هست رو انتخاب کن")
    return folder_path

def merge_all_docs_with_gui():
    """مرج کردن همه فایل‌های .docx از پوشه انتخاب شده"""
    folder_path = select_folder()

    if not folder_path:
        print("هیچ پوشه‌ای انتخاب نشد!")
        return

    docx_files = [f for f in os.listdir(folder_path) if f.endswith('.docx')]

    if not docx_files:
        print("هیچ فایل .docx ای در این پوشه پیدا نشد!")
        return

    docx_files.sort()

    print(f"📁 پوشه: {folder_path}")
    print(f"📄 تعداد {len(docx_files)} فایل پیدا شد:")
    for f in docx_files:
        print(f"  - {f}")

    # مرج کردن
    merged_doc = Document()
    for i, file_name in enumerate(docx_files):
        file_path = os.path.join(folder_path, file_name)
        doc = Document(file_path)

        if i > 0:
            merged_doc.add_page_break()

        for element in doc.element.body:
            merged_doc.element.body.append(element)

    output_path = os.path.join(folder_path, "merged_all.docx")
    merged_doc.save(output_path)
    print(f"\n✅ مرج انجام شد! فایل نهایی: {output_path}")

# ========== اجرا ==========
if __name__ == "__main__":
    merge_all_docs_with_gui()
