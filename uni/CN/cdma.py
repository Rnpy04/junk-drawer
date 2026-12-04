import numpy as np

# ۱. تعریف کدهای متعامد (مثال: کدهای والش - Walsh Codes)
# شرط مهم: ضرب داخلی هر دو کد متفاوت باید صفر شود.
code_A = np.array([ 1,  1,  1,  1])
code_B = np.array([ 1, -1,  1, -1])
code_C = np.array([ 1,  1, -1, -1])

# طول کد (تعداد چیپ‌ها)
N = len(code_A)

# ۲. داده‌های فرستنده‌ها
# تبدیل منطق: بیت 1 -> +1 ، بیت 0 -> -1 ، سکوت -> 0
data_A = 1   # فرستنده A می‌خواهد بیت ۱ بفرستد
data_B = -1  # فرستنده B می‌خواهد بیت ۰ بفرستد
data_C = 0   # فرستنده C چیزی نمی‌فرستد (سکوت)

# ۳. رمزگذاری سیگنال‌ها (ضرب داده در کد)
signal_A = data_A * code_A
signal_B = data_B * code_B
signal_C = data_C * code_C

print(f"Code A: {code_A}")
print(f"Code B: {code_B}")
print(f"Code C: {code_C}")
print()

print(f"Signal A: {signal_A}")
print(f"Signal B: {signal_B}")
print(f"Signal C: {signal_C}")

# ۴. ترکیب سیگنال‌ها در هوا / کابل (جمع سیگنال‌ها)
channel_signal = signal_A + signal_B + signal_C
print(f"\n--- Channel Signal (Mixed) ---")
print(f"Combined: {channel_signal}")

# ۵. رمزگشایی در گیرنده
# گیرنده می‌خواهد فقط پیام A را بخواند. سیگنال کانال را در کد A ضرب و میانگین می‌گیرد.
def decode(channel_sig, receiver_code):
    # فرمول ریاضی: (Channel * Code) / N
    decoded_value = np.dot(channel_sig, receiver_code) / len(receiver_code)

    # تفسیر نتیجه
    if decoded_value == 1:
        return "bit 1"
    elif decoded_value == -1:
        return "bit 0"
    else:
        return "no data"

print(f"\n--- Decoding at Receivers ---")
print(f"Receiver looking for A's data: {decode(channel_signal, code_A)}")
print(f"Receiver looking for B's data: {decode(channel_signal, code_B)}")
print(f"Receiver looking for C's data: {decode(channel_signal, code_C)}")
