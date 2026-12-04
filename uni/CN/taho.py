class TCP_Timeline_Simulator:
    def __init__(self, initial_ssthresh=64):
        self.cwnd = 1
        self.ssthresh = initial_ssthresh
        self.phase = "Slow Start"
        self.total_packets_sent = 0

    def process_rtt(self, event="ACK"):

        packets_sent_this_rtt = self.cwnd

        if event == "ACK":
            if self.cwnd < self.ssthresh:
                self.phase = "Slow Start"
                # در یک RTT کامل در حالت شروع آرام، پنجره دو برابر می‌شود
                self.cwnd *= 2
            else:
                self.phase = "Congestion Avoidance"
                # در حالت پرهیز از ازدحام، در هر RTT یک واحد اضافه می‌شود
                self.cwnd += 1

        elif event == "3DUP":
            self.ssthresh = max(self.cwnd // 2, 2)
            # self.cwnd = self.ssthresh + 3
            self.cwnd = 1
            self.phase = "Slow Start"

        elif event == "TIMEOUT":
            self.ssthresh = max(self.cwnd // 2, 2)
            self.cwnd = 1
            self.phase = "Slow Start"
        self.total_packets_sent += packets_sent_this_rtt
        return self.cwnd, self.ssthresh, self.phase ,self.total_packets_sent

# ==========================================
# تنظیمات کاربر: مشخص کردن خطاها در RTTهای دلخواه
# ==========================================
# فرمت: { شماره RTT : نوع رویداد }
# انواع رویداد: "3DUP" یا "TIMEOUT"
events_timeline = {
    16: "3DUP",      # در دور چهارم ۳ ACK تکراری رخ دهد
    22: "TIMEOUT",   # در دور هشتم تایم‌اوت رخ دهد
    # 12: "3DUP"      # در دور دوازدهم مجدداً ۳ ACK تکراری رخ دهد
}

total_rtts_to_simulate = 27
tcp = TCP_Timeline_Simulator(initial_ssthresh=32)

print(f"{'RTT':<5} | {'Event':<8} | {'cwnd':<5} | {'ssthresh':<8} | {'Phase'} | {'Total Sent'}")
print("-" * 75)

for rtt in range(1, total_rtts_to_simulate + 1):
    # بررسی اینکه آیا برای این دور خطایی تعریف شده است یا خیر
    current_event = events_timeline.get(rtt, "ACK")

    # اعمال رویداد روی شبیه‌ساز
    cwnd, ssthresh, phase ,total_sent= tcp.process_rtt(current_event)

    print(f"{rtt:<5} | {current_event:<8} | {cwnd:<5} | {ssthresh:<8} | {phase} | {total_sent}")



#ایندکس های  من یکی بیشتره گاهی
