import math

# =====================================================================
# ۱. الگوریتم دایجسترا (Dijkstra's Link-State Algorithm)
# =====================================================================
def run_dijkstra(graph, source):
    print("\n" + "="*40)
    print(f"  DIJKSTRA'S LINK-STATE ALGORITHM (Source: {source})")
    print("="*40)

    nodes = sorted(list(graph.keys()))
    N_prime = [source]

    # مقداردهی اولیه (Initialization)
    D = {node: float('inf') for node in nodes}
    p = {node: None for node in nodes}

    for neighbor, cost in graph[source].items():
        D[neighbor] = cost
        p[neighbor] = source
    D[source] = 0

    # آماده‌سازی سربرگ جدول خروجی مطابق اسلایدها
    remaining_nodes = [n for n in nodes if n != source]
    header = f"{'Step':<5} | {'N\'':<20} | " + " | ".join([f"D({n}),p({n})" for n in remaining_nodes])
    print(header)
    print("-" * len(header))

    def fmt_cell(n):
        if D[n] == float('inf'):
            return "∞"
        return f"{D[n]},{p[n]}"

    # چاپ گام ۰ (Initialization)
    n_prime_str = "".join(N_prime)
    row_str = f"{0:<5} | {n_prime_str:<20} | " + " | ".join([fmt_cell(n).center(9) for n in remaining_nodes])
    print(row_str)

    # حلقه اصلی الگوریتم (Loop)
    step = 1
    while len(N_prime) < len(nodes):
        # پیدا کردن گرهی که در N' نیست و D(w) آن مینیمم است
        min_val = float('inf')
        w = None
        for n in nodes:
            if n not in N_prime and D[n] < min_val:
                min_val = D[n]
                w = n

        if w is None:  # اگر گراف ناپیوسته باشد
            break

        N_prime.append(w)

        # بروزرسانی هزینه همسایه‌ها: D(v) = min( D(v), D(w) + c(w,v) )
        for v in graph[w]:
            if v not in N_prime:
                if D[w] + graph[w][v] < D[v]:
                    D[v] = D[w] + graph[w][v]
                    p[v] = w

        n_prime_str = "".join(N_prime)
        row_str = f"{step:<5} | {n_prime_str:<20} | " + " | ".join([fmt_cell(n).center(9) for n in remaining_nodes])
        print(row_str)
        step += 1
def run_distance_vector(graph, display_mode='vector', use_poisoned_reverse=True, link_to_break=None):
    """
    display_mode: 'vector' or 'matrix'
    use_poisoned_reverse: True/False برای فعال‌سازی منطق مسموم‌سازی معکوس
    link_to_break: یک تاپل از دو گره که بعد از اولین همگرایی قطع می‌شود (مثلاً ('2', '4'))
    """
    print("\n" + "="*65)
    print("  DISTANCE VECTOR ROUTING (Bellman-Ford)")
    print(f"  [Poisoned Reverse: {'ON' if use_poisoned_reverse else 'OFF'}]")
    print("="*65)

    nodes = sorted(list(graph.keys()))
    neighbors = {x: list(graph[x].keys()) for x in nodes}

    tables = {}
    next_hop = {} # ذخیره گام بعدی برای هر مقصد

    # مقداردهی اولیه
    for x in nodes:
        tables[x] = {}
        next_hop[x] = {}
        tables[x][x] = {d: float('inf') for d in nodes}
        tables[x][x][x] = 0
        next_hop[x][x] = x

        for d, cost in graph[x].items():
            tables[x][x][d] = cost
            next_hop[x][d] = d

        for y in neighbors[x]:
            if y != x:
                tables[x][y] = {d: float('inf') for d in nodes}

    t = 0
    print(f"\n>>> Iteration t = {t} (Initial State) <<<")
    _print_dv_state(tables, nodes, display_mode)

    link_broken_flag = False # فلگ برای اینکه بدانیم لینک قطع شده یا نه

    while True:
        t += 1
        changed = False
        new_tables = {x: {y: tables[x][y].copy() for y in tables[x]} for x in nodes}

        # فاز ۱: ارسال بردارها به همسایه‌ها (همراه با بررسی Poisoned Reverse)
        for x in nodes:
            for y in neighbors[x]:
                for d in nodes:
                    # اگر x بخواهد به d برود و گام بعدی‌اش y باشد -> به y دروغ می‌گوید!
                    if use_poisoned_reverse and next_hop[x].get(d) == y and d != y:
                        new_tables[y][x][d] = float('inf') # دروغ (مسموم‌سازی)
                    else:
                        new_tables[y][x][d] = tables[x][x][d] # واقعیت

        # فاز ۲: محاسبه مجدد (بلمن-فورد)
        for x in nodes:
            for d in nodes:
                if x == d:
                    continue

                min_cost = float('inf')
                best_hop = None

                for y in neighbors[x]:
                    # هزینه لینک مستقیم به y + هزینه‌ای که y ادعا کرده تا d دارد
                    cost_via_y = graph[x].get(y, float('inf')) + new_tables[x][y][d]
                    if cost_via_y < min_cost:
                        min_cost = cost_via_y
                        best_hop = y

                if min_cost != new_tables[x][x][d] or best_hop != next_hop[x].get(d):
                    new_tables[x][x][d] = min_cost
                    next_hop[x][d] = best_hop
                    changed = True

        tables = new_tables

        if changed:
            print(f"\n>>> Iteration t = {t} <<<")
            _print_dv_state(tables, nodes, display_mode)

        # اگر تغییری نداشتیم یعنی به پایداری رسیده‌ایم
        if not changed:
            if link_to_break and not link_broken_flag:
                u, v = link_to_break
                print(f"\n[!] NETWORK EVENT: Link between {u} and {v} has FAILED!")
                # قطع کردن لینک در گراف
                graph[u][v] = float('inf')
                graph[v][u] = float('inf')
                # آپدیت فوری جدول خود گره‌ها
                tables[u][u][v] = float('inf')
                tables[v][v][u] = float('inf')

                link_broken_flag = True
                changed = True # مجبور کردن حلقه به ادامه برای همگرایی مجدد

                print(f"\n>>> Iteration t = {t} (After Link Failure) <<<")
                _print_dv_state(tables, nodes, display_mode)
            else:
                print("\n[+] Routing tables stabilized. Algorithm converged successfully.")
                break
# def run_distance_vector(graph, display_mode='vector'):
#     """
#     display_mode can be 'vector' (simple lists) or 'matrix' (full node tables like the image).
#     """
#     print("\n" + "="*55)
#     print("  DISTANCE VECTOR ROUTING ALGORITHM (Bellman-Ford)")
#     if display_mode == 'matrix':
#         print("  [Display Mode: Matrix / Local Node Tables]")
#     print("="*55)

#     nodes = sorted(list(graph.keys()))

#     # تعیین همسایه‌ها برای هر گره (در گراف جهت‌دار، گره از همسایه‌های مستقیم خود آپدیت می‌گیرد)
#     neighbors = {x: list(graph[x].keys()) for x in nodes}

#     # شبیه‌سازی جداول محلی درون هر گره
#     # tables[x][y][d] = هزینه مسیر از گره y به مقصد d از دید گره x
#     tables = {}
#     for x in nodes:
#         tables[x] = {}
#         # هر گره یک سطر برای خودش دارد
#         tables[x][x] = {d: float('inf') for d in nodes}
#         tables[x][x][x] = 0
#         for d, cost in graph[x].items():
#             tables[x][x][d] = cost

#         # و یک سطر برای هر یک از همسایه‌هایش (در ابتدا بی‌نهایت)
#         for y in neighbors[x]:
#             if y != x:
#                 tables[x][y] = {d: float('inf') for d in nodes}

#     t = 0
#     print(f"\n>>> Iteration t = {t} (Initial State) <<<")
#     _print_dv_state(tables, nodes, display_mode)

#     # شروع گام‌های تکرار تا زمان پایدار شدن بردارهای شبکه (Convergence)
#     while True:
#         t += 1
#         changed = False

#         # یک کپی عمیق می‌گیریم تا تبادل اطلاعات همزمان شبیه‌سازی شود
#         new_tables = {x: {y: tables[x][y].copy() for y in tables[x]} for x in nodes}

#         # فاز ۱: ارسال بردارها به همسایه‌ها
#         for x in nodes:
#             for y in neighbors[x]:
#                 # گره x بردار فاصله‌ی اختصاصی گره y را از مرحله قبل دریافت می‌کند
#                 if y in tables and y in tables[y]:
#                     new_tables[x][y] = tables[y][y].copy()

#         # فاز ۲: محاسبه مجدد بردار اختصاصی هر گره با استفاده از معادله بلمن-فورد
#         for x in nodes:
#             for d in nodes:
#                 if x == d:
#                     continue

#                 # فرمول بلمن-فورد: D_x(d) = min_v { c(x,v) + D_v(d) }
#                 min_cost = float('inf')
#                 for y in neighbors[x]:
#                     cost_via_y = graph[x][y] + new_tables[x][y][d]
#                     if cost_via_y < min_cost:
#                         min_cost = cost_via_y

#                 if min_cost != new_tables[x][x][d]:
#                     new_tables[x][x][d] = min_cost
#                     changed = True

#         tables = new_tables

#         print(f"\n>>> Iteration t = {t} <<<")
#         _print_dv_state(tables, nodes, display_mode)

#         if not changed:
#             print("\n[+] Routing tables stabilized. Algorithm converged successfully.")
#             break

def _print_dv_state(tables, nodes, display_mode):
    """تابع کمکی برای چاپ وضعیت جداول بسته به حالت انتخاب شده"""
    if display_mode == 'vector':
        for x in nodes:
            vectors = [f"{y}: {tables[x][x][y] if tables[x][x][y] != float('inf') else '∞'}" for y in nodes]
            print(f"Node {x}'s vector -> [" + ", ".join(vectors) + "]")

    elif display_mode == 'matrix':
        for x in nodes:
            print(f"\n--- Node {x} Table ---")
            # چاپ سربرگ جدول
            header = f"{'V':<4}| " + " | ".join([f"{n:<4}" for n in nodes])
            print(header)
            print("-" * len(header))

            # چاپ سطرهای جدول (سطر گره خودش و همسایه‌هایش)
            for y in sorted(tables[x].keys()):
                row_str = f"{y:<4}| "
                cells = []
                for d in nodes:
                    val = tables[x][y][d]
                    val_str = "∞" if val == float('inf') else str(val)
                    cells.append(f"{val_str:<4}")
                row_str += " | ".join(cells)
                # با ستاره کردن سطر متعلق به خود گره، خوانایی را بالا می‌بریم
                if y == x:
                    row_str += "  <-- (Own Vector)"
                print(row_str)
# گراف مثال اول اسلایدها (برای دایجسترا)
graph_example_0 = {
    'u': {'v': 2, 'w': 5, 'x': 1},
    'v': {'u': 2, 'w': 3, 'x': 2},
    'w': {'u': 5, 'v': 3, 'x': 3, 'y': 1, 'z': 5},
    'x': {'u': 1, 'v': 2, 'w': 3, 'y': 1},
    'y': {'x': 1, 'w': 1, 'z': 2},
    'z': {'w': 5, 'y': 2}
}

graph_example_1 = {
    'u': {'v': 7, 'w': 3, 'x': 5},
    'v': {'u': 7, 'w': 3, 'y': 4},
    'w': {'u': 3, 'v': 3, 'x': 4, 'y': 8},
    'x': {'u': 5, 'z': 9, 'w': 4, 'y': 7},
    'y': {'x': 7, 'w': 8, 'z': 2,'v':4},
    'z': {'x': 9, 'y': 2}
}

# گراف مثال دوم اسلاید صفحه 5-28 (برای دیستنس وکتور)
# graph_example_2 = {
#     'u': {'v': 5, 'w': 3, 'x': 7},
#     'v': {'u': 5, 'w': 4, 'x': 3, 'y': 4},
#     'w': {'u': 3, 'v': 4, 'x': 3, 'z': 2},
#     'x': {'u': 7, 'v': 3, 'w': 3, 'y': 8, 'z': 7},
#     'y': {'v': 4, 'x': 8, 'z': 9},
#     'z': {'w': 2, 'x': 7, 'y': 9}
# }
# graph_example_2 = {
#     'a': {'b': 8, 'd': 1},
#     'b': {'a': 8, 'c': 1, 'e': 1},
#     'c': {'b': 1},
#     'd': {'a': 1, 'e': 1, 'g': 1},
#     'e': {'b': 1, 'd': 1, 'f': 1,'h':1},
#     'f': {'e': 1, 'i': 1},
#     'g':{'d':1,'h':1},
#     'h':{'e':1,'g':1,'i':1},
#     'i' :{'h':1,'f':1}
# }
graph_example_2 = {
    'a': {'b': 2, 'c': 7},
    'b': {'a': 2, 'c': 1, },
    'c': {'b': 1,'a':7},
}

graph_example_1 = {
    'a': {'b': 1, 'd': 5},
    'b': {'a': 1, 'c': 4,'d':3 },
    'c': {'b': 4,'e':7},
    'd': {'a':5,'b':3,'e':1,'g':4},
    'e': {'c':7,'d':1,'g':2,'f':1},
    'f':{'e':1,'g':10},
    'g': {'d':4,'e':2,'f':10}
}
graph_example_9 = {
    'z': {'y': 12, 'x': 8},
    'x': {'z': 8, 'y': 6, 'v': 3,'w':6},
    'y': {'z': 12, 'x': 6, 't': 7, 'v': 8},
    'v': {'y':8, 'x': 3,'t':4,'u':3,'w':4},
    'w': {'x': 6, 'v': 4, 'u': 3},
    't': {'y': 7, 'u': 2,'v':4},
    'u': {'w': 3, 't': 2,'v':3}
}
graph_example_20 = {
    'A': {'B': 1,'D':5},
    'B': {'A': 1, 'D': 3,'C':4},
    'C': {'B': 4, 'E': 7},
    'D': {'B': 3, 'E': 1,'A':5,'G':4},
    'E': {'D': 1, 'F': 1,'C':7,'G':2},
    'F': {'E': 1, 'G': 10},
    'G': {'F': 10, 'E': 2,'D':4}
}

graph_1 = {
    'A': {'F': 8, 'E': 4, 'G': 7, 'B': 10},
    'B': {'A': 10, 'G': 4, 'C': 3},
    'C': {'B': 3, 'G': 3, 'D': 0},
    'D': {'E': 8, 'G': 4, 'C': 0},
    'E': {'A': 4, 'F': 2, 'G': 6, 'D': 8},
    'F': {'A': 8, 'E': 2},
    'G': {'A': 7, 'E': 6, 'D': 4, 'C': 3, 'B': 4}
}

graph_2 = {
    'U': {'V': 2, 'Y': 2},
    'V': {'U': 2, 'X': 3, 'Z': 5},
    'X': {'V': 3, 'Y': 3, 'Z': 2},
    'Y': {'U': 2, 'X': 3},
    'Z': {'V': 5, 'X': 2}
}

graph_3 = {
    'A1': {'A2': 2, 'A3': 3,'A4':1},
    'A2': {'A1': 3, 'A3': 1, 'A4': 1},
    'A3': {'A1': 5, 'A2': 6},
    'A4': {'A2': 1, 'A1': 6},
}
graph_x={
    'x':{'y':3,'z':1},
    'y':{'x':5,'z':6},
    'z':{'x':6,'y':1}


}
graph = {
    'a': {'b': 4, 'c': 3},
    'b': {'a': 4, 'f': 5, 'e': 12},
    'c': {'a': 3, 'd': 7, 'e': 10},
    'd': {'c': 7, 'e': 2},
    'e': {'b': 12, 'c': 10, 'd': 2, 'z': 5},
    'f': {'b': 5, 'z': 16},
    'z': {'f': 16, 'e': 5}
}

if __name__ == "__main__":
    # ۱. اجرای دایجسترا روی گراف اول با مبدا گره u
    run_dijkstra(graph, source='d')

    # ۲. اجرای دیستنس وکتور روی گراف دوم
    # run_distance_vector(graph_3,display_mode='matrix',use_poisoned_reverse=True,link_to_break=('A2', 'A4'))
    # , use_poisoned_reverse=True, link_to_break=('2', '4')
