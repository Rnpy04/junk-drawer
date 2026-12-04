def calculate_checksum(words):
    if not words:
        return 0, 0xffff

    # 1. همه اعداد را با هم جمع می‌کنیم (می‌تواند تا ۳۲ بیت یا بیشتر بزرگ شود)
    total = sum(words)

    # 2. حلقه‌ای که بیت‌های نقلی (Carry) را به انتها اضافه می‌کند
    #    تا زمانی که عدد کوچک‌تر یا مساوی ۱۶ بیت (حداکثر 0xffff) شود
    while total >> 16:  # تا وقتی که بیتی بالاتر از ۱۶ بیت وجود دارد
        # (total & 0xffff) = ۱۶ بیت پایینی
        # (total >> 16) = بیت‌های نقلی که به سمت راست منتقل شده‌اند
        total = (total & 0xffff) + (total >> 16)

    # حالا total یک عدد ۱۶ بیتی (بین ۰ تا ۶۵۵۳۵) است
    sum_with_carry = total

    # 3. محاسبه چک‌سام نهایی = مکمل یک (معکوس کردن بیت‌ها)
    checksum = ~total & 0xffff

    return sum_with_carry, checksum


# =============================================
# مثال استفاده (آزمایش با اعداد دلخواه)
# =============================================

# یک سری عدد ۱۶ بیتی (مثل داده‌های یک بسته ساده)
# my_numbers = [0x6660, 0x5555, 0x8F0C]
my_numbers = [0xE666, 0xD555]

# محاسبه
sum_carry, checksum = calculate_checksum(my_numbers)

print(f"0x{checksum:04x}")
