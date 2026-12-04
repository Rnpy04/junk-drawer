import math

def sum_geometric_formula(a, r, n):
    """
    جمع n جمله اول دنباله هندسی با استفاده از فرمول
    a: جمله اول
    r: نسبت مشترک
    n: تعداد جملات
    """
    if n <= 0:
        return 0
    if r == 1:
        return a * n
    return a * (1 - r**n) / (1 - r)

def sum_geometric_infinite(a, r):
    """
    جمع جملات دنباله هندسی تا بی نهایت (همگرا)
    شرط همگرایی: |r| < 1
    """
    if abs(r) >= 1:
        raise ValueError("نسبت مشترک باید کوچکتر از 1 و بزرگتر از -1 باشد (|r| < 1)")
    return a / (1 - r)

def sum_geometric_loop(a, r, n):
    """
    جمع n جمله اول با استفاده از حلقه (برای درک بهتر)
    """
    total = 0
    term = a
    for i in range(n):
        total += term
        term *= r
    return total
import sympy as sp

# تعریف متغیرهای نمادین (a و جمله اول)
a = sp.symbols('a', positive=True, real=True)  # a باید مثبت باشد
first_term = sp.symbols('first', positive=True, real=True)

# تعریف نسبت و تعداد جملات بر اساس متغیر a
r = 1 + a
n = (sp.log(2) / sp.log(r)) +1 # لگاریتم در پایه (1+a)

# فرمول اصلی مجموع دنباله هندسی
S = first_term * (r**n - 1) / (r - 1)

# ساده‌سازی عبارت
S_simplified = sp.simplify(S)

print("عبارت ساده‌شده مجموع:")
print(S_simplified)  # خروجی: first/a

# حالا می‌توانیم یک مقدار عددی برای a و first جایگذاری کنیم
a_val = 1
first_val = 1
result = S_simplified.subs({a: a_val, first_term: first_val})

print(f"\nجایگذاری a={a_val} و جمله اول={first_val} => نتیجه: {result}")

# مثال‌ها
# if __name__ == "__main__":
    # مثال 1: 1 + 2 + 4 + 8 (a=1, r=2, n=4) => 15
    # print(sum_geometric_formula(1, , 4)) # خروجی: 15
    # print(sum_geometric_loop(1, 2, 4))   # خروجی: 15

    # مثال 2: 1 + 1/2 + 1/4 + 1/8 + ... (a=1, r=0.5) => 2
    # print(sum_geometric_infinite(1, 0.5)) # خروجی: 2.0
