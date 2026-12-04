import tkinter as tk
import pyautogui
import keyboard

class AutoScrollerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Scroller - اسکرول خودکار")
        self.root.geometry("350x250")
        self.root.resizable(False, False)

        # متغیر کنترل وضعیت اسکرول
        self.is_scrolling = False

        # --- طراحی رابط کاربری ---
        tk.Label(root, text="تنظیمات اسکرول خودکار", font=("Arial", 14, "bold")).pack(pady=10)

        # تنظیم سرعت (تعداد پیکسل در هر پرش)
        tk.Label(root, text="سرعت (مقدار پیکسل در هر پرش):").pack()
        self.speed_var = tk.IntVar(value=30)
        self.speed_slider = tk.Scale(root, from_=5, to=100, orient=tk.HORIZONTAL, variable=self.speed_var)
        self.speed_slider.pack()

        # تنظیم تاخیر (فاصله زمانی بین پرش‌ها)
        tk.Label(root, text="تاخیر بین پرش‌ها (میلی‌ثانیه):").pack()
        self.delay_var = tk.IntVar(value=50)
        self.delay_slider = tk.Scale(root, from_=10, to=500, orient=tk.HORIZONTAL, variable=self.delay_var)
        self.delay_slider.pack()

        # برچسب وضعیت
        self.status_label = tk.Label(root, text="وضعیت: متوقف شده 🔴", fg="red", font=("Arial", 10, "bold"))
        self.status_label.pack(pady=15)

        tk.Label(root, text="برای شروع/توقف، کلید F8 را فشار دهید", fg="gray").pack()

        # تعریف کلید میانبر سراسری
        keyboard.add_hotkey('f8', self.toggle_scrolling)

        # شروع حلقه اصلی برای چک کردن و انجام اسکرول
        self.scroll_loop()

    def toggle_scrolling(self):
        self.is_scrolling = not self.is_scrolling
        if self.is_scrolling:
            self.status_label.config(text="وضعیت: در حال اسکرول 🟢", fg="green")
        else:
            self.status_label.config(text="وضعیت: متوقف شده 🔴", fg="red")

    def scroll_loop(self):
        if self.is_scrolling:
            # اسکرول به سمت پایین (مقدار منفی)
            pyautogui.scroll(-self.speed_var.get())

        # تکرار تابع با توجه به تاخیر تنظیم شده
        self.root.after(self.delay_var.get(), self.scroll_loop)

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoScrollerApp(root)
    root.mainloop()
