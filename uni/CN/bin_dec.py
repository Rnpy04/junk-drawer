class BinaryDecimalConverter:
    """کلاس تبدیل اعداد باینری و دسیمال به یکدیگر"""

    @staticmethod
    def binary_to_decimal(binary_str):
        """باینری → دسیمال (عدد صحیح)"""
        return int(binary_str, 2)

    @staticmethod
    def decimal_to_binary(decimal_num):
        """دسیمال → باینری (عدد صحیح)"""
        return bin(decimal_num)[2:]

    @staticmethod
    def binary_float_to_decimal(binary_str):
        """باینری اعشاری → دسیمال"""
        if '.' not in binary_str:
            return int(binary_str, 2)
        int_part, frac_part = binary_str.split('.')
        result = int(int_part, 2) if int_part else 0
        for i, bit in enumerate(frac_part):
            if bit == '1':
                result += 2 ** (-(i + 1))
        return result

    @staticmethod
    def decimal_to_binary_float(decimal_num, precision=5):
        """دسیمال اعشاری → باینری"""
        int_part = int(decimal_num)
        frac_part = decimal_num - int_part
        bin_int = bin(int_part)[2:] if int_part > 0 else '0'
        bin_frac = ''
        for _ in range(precision):
            frac_part *= 2
            bit = int(frac_part)
            bin_frac += str(bit)
            frac_part -= bit
        return f"{bin_int}.{bin_frac}" if bin_frac else bin_int

# ====== استفاده ======
conv = BinaryDecimalConverter()

# عدد صحیح
print(conv.binary_to_decimal('1001'))        # 13
print(conv.binary_to_decimal('101110000'))        # 13
# print(conv.binary_to_decimal('1001'))        # 13

# print(conv.decimal_to_binary(13))            # '1101'

# عدد اعشاری
# print(conv.binary_float_to_decimal('1101.101'))  # 13.625
# print(conv.decimal_to_binary_float(13.625, 4))   # '1101.1010'
