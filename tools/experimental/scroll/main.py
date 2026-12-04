import pyautogui
import time

# ۵ ثانیه تاخیر اولیه تا وقت داشته باشید فایل Word یا PDF را باز کنید و روی آن کلیک کنید
print("5 sec")
time.sleep(5)

# تنظیمات سرعت (مقدار منفی برای اسکرول به پایین است)
scroll_amount = -2 # مقدار اسکرول در هر مرحله (برای سرعت بیشتر عدد منفی بزرگتری بدهید)
delay_between_scrolls = 0.01  # تاخیر بین هر اسکرول به ثانیه

print("اسکرول خودکار شروع شد. برای توقف، نشانگر ماوس را سریع به یکی از ۴ گوشه مانیتور ببرید.")

try:
    while True:
        pyautogui.scroll(scroll_amount)
        time.sleep(delay_between_scrolls)
except pyautogui.FailSafeException:
    # قابلیت FailSafe پایتون: اگر ماوس را به گوشه‌های صفحه ببرید برنامه متوقف می‌شود
    print("stoped.")
