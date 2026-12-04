import math
import ipaddress
import math
import ipaddress
def calculate_vlsm_smart(base_network_cidr, requirements):
    try:
        main_network = ipaddress.IPv4Network(base_network_cidr)
    except ValueError as e:
        print(f"خطا: {e}")
        return

    # مرتب‌سازی نزولی نیازمندی‌ها
    sorted_reqs = sorted(requirements.items(), key=lambda x: x[1], reverse=True)
    available_blocks = [main_network]

    print(f"Network : {base_network_cidr}")
    print("-" * 120)
    print(f"{'Name':<20} | {'Req':<5} | {'Allocated CIDR':<18} | {'Subnet Mask':<15} | {'Range':<33} | {'Broadcast'}")
    print("-" * 120)

    for name, req_hosts in sorted_reqs:
        remaining_hosts = req_hosts
        part_number = 1

        while remaining_hosts > 0:
            # ۱. محاسبه حالت استاندارد و ایده‌آل
            ideal_bits = math.ceil(math.log2(remaining_hosts + 2))
            ideal_capacity = (2 ** ideal_bits) - 2

            # ۲. محاسبه میزان هدررفت (آی‌پی‌های خالی)
            waste = ideal_capacity - remaining_hosts

            # ۳. هوش مصنوعی سیستم: اگر هدررفت بیشتر از 40 درصد نیاز ما بود، شبکه را بشکن!
            if waste >= (remaining_hosts * 0.40) and ideal_bits > 2:
                host_bits = ideal_bits - 1  # گرفتن بزرگترین ساب‌نتِ کوچکتر از نیاز کل
            else:
                host_bits = ideal_bits      # اختصاص ساب‌نت کامل

            allocated_capacity = (2 ** host_bits) - 2
            new_prefix = 32 - host_bits
            allocated_subnet = None

            # ۴. پیدا کردن اولین جای خالی
            for i, block in enumerate(available_blocks):
                if block.prefixlen <= new_prefix:
                    subnets = list(block.subnets(new_prefix=new_prefix))
                    allocated_subnet = subnets[0]

                    available_blocks.pop(i)
                    available_blocks.extend(subnets[1:])
                    available_blocks.sort(key=lambda x: x.network_address)
                    break

            # ۵. چاپ خروجی
            if allocated_subnet:
                first_ip = allocated_subnet.network_address + 1
                last_ip = allocated_subnet.broadcast_address - 1
                usable_range = f"{first_ip} - {last_ip}"

                # اگر شبکه شکسته شده بود، نام پارت را کنار آن بنویس
                display_name = f"{name} (Part {part_number})" if part_number > 1 or allocated_capacity < remaining_hosts else name

                print(f"{display_name:<40} | {allocated_capacity:<5} | {str(allocated_subnet):<18} | {str(allocated_subnet.netmask):<15} | {usable_range:<33} | {allocated_subnet.broadcast_address}")

                remaining_hosts -= allocated_capacity
                part_number += 1
            else:
                print(f"{name:<40} | {remaining_hosts:<5} | {'Not enough space':<18} | {'-':<15} | {'-':<33} | {'-'}")
                break
def calculate_vlsm(base_network_cidr, requirements):
    try:
        # ساخت شیء شبکه اصلی
        main_network = ipaddress.IPv4Network(base_network_cidr)
    except ValueError as e:
        print(f"خطا: آدرس شبکه وارد شده معتبر نیست! {e}")
        return

    # ۱. مرتب‌سازی بخش‌ها بر اساس تعداد هاست به صورت نزولی (بزرگ به کوچک)
    sorted_reqs = sorted(requirements.items(), key=lambda x: x[1], reverse=True)

    # لیست برای نگهداری بلوک‌های شبکه آزاد جهت خرد کردن
    available_blocks = [main_network]

    print(f"network : {base_network_cidr}")
    print("-" * 115)
    print(f"{'name  / ':<35} | {'req':<5} | {'Allocated CIDR':<18} | {' subnet mask':<15} | {'range':<33} | {'Broadcast'}")
    print("-" * 115)

    for name, req_hosts in sorted_reqs:
        # تعداد کل آی‌پی‌های مورد نیاز (تعداد کلاینت + ۲ برای Network ID و Broadcast)
        total_needed_ips = req_hosts + 2

        # محاسبه تعداد بیت‌های مورد نیاز برای بخش Host
        host_bits = math.ceil(math.log2(total_needed_ips))

        # ساب‌نت ماسک یا همان Prefix جدید (مثلاً 24 یا 20)
        new_prefix = 32 - host_bits

        allocated_subnet = None

        # پیدا کردن اولین بلوک آزاد که گنجایش این ساب‌نت جدید را داشته باشد
        for i, block in enumerate(available_blocks):
            if block.prefixlen <= new_prefix:
                # خرد کردن بلوک بزرگتر به ساب‌نت‌هایی با اندازه مورد نظر ما
                subnets = list(block.subnets(new_prefix=new_prefix))
                allocated_subnet = subnets[0]

                # حذف بلوک مصرف شده و اضافه کردن بقیه زیرشبکه‌های خرد شده به لیست آزادها
                available_blocks.pop(i)
                available_blocks.extend(subnets[1:])

                # مرتب‌سازی مجدد بلوک‌های آزاد بر اساس آدرس آی‌پی برای حفظ نظم
                available_blocks.sort(key=lambda x: x.network_address)
                break

        # چاپ نتیجه برای بخش جاری
        if allocated_subnet:
            first_ip = allocated_subnet.network_address + 1
            last_ip = allocated_subnet.broadcast_address - 1
            usable_range = f"{first_ip} - {last_ip}"

            print(f"{name:<45} | {req_hosts:<5} | {str(allocated_subnet):<18} | {str(allocated_subnet.netmask):<15} | {usable_range:<33} | {allocated_subnet.broadcast_address}")
        else:
            print(f"{name:<45} | {req_hosts:<5} | {'not enough space':<18} | {'-':<15} | {'-':<33} | {'-'}")


def calculate_flsm(base_network_cidr, requirements):
    network = ipaddress.IPv4Network(base_network_cidr)


    # تقسیم شبکه به 4 ساب‌نت مساوی (اضافه کردن 2 بیت -> تبدیل /19 به /21)
    subnets = list(network.subnets(prefixlen_diff=2))

    print(f" neteork: {base_network_cidr}")
    print("=" * 50)

    # اختصاص هر ساب‌نت به یک بخش و چاپ جزئیات
    for i in range(4):
        subnet = subnets[i]
        print(f"NetID:        {subnet.network_address}/{subnet.prefixlen}")
        print(f"NetMask:      {subnet.netmask}")
        print(f"First IP:     {subnet.network_address + 1}")
        print(f"Last IP:      {subnet.broadcast_address - 1}")
        print(f"Broadcast:    {subnet.broadcast_address}")
        print("-" * 50)
# ==========================================
# وارد کردن داده‌های اختصاصی سوال شما
# ==========================================
base_ip = '129.99.0.0/16'

organization_requirements = {
    'Philadelphia - Op1': 2150,
    'Chicago Bld 2 - HQ': 1580,
    'Philadelphia - Op2': 975,
    'Philadelphia - Sales': 575,
    'Chicago Bld 1 - Acc': 370,
    'Chicago Bld 2 - Eng': 200,
    'Chicago Bld 1 - Legal': 120,
    'Boston - Sales': 110,
    'Toronto - Sales': 75
}

# base_ip = '192.168.32.0/19'

# # نیازمندی‌های سازمان شما (تعداد کلاینت‌ها)
# organization_requirements = {
#     'Clients': 85,
#     'Servers (DC)': 120,
#     'DMZ': 152,
#     'Wireless': 150
# }

# base_ip = '89.224.184.0/22'

# # نیازمندی‌های سازمان شما (تعداد کلاینت‌ها)
# organization_requirements = {
#     '1': 440,
#     '2': 60,
#     '3': 300
# }
# اجرای تابع
calculate_vlsm(base_ip, organization_requirements)
# calculate_vlsm_smart(base_ip, organization_requirements)

# calculate_flsm(base_ip, organization_requirements)
