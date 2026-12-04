class VacuumEnvironment:
    def __init__(self):
        # وضعیت اولیه محیط: هر دو اتاق کثیف هستند و عامل در اتاق A است
        self.status = {'A': 'Dirty', 'B': 'Dirty'}
        self.agent_location = 'A'

    def get_percept(self):
        # ادراک فعلی: (مکان فعلی عامل, وضعیت کثیفی مکان فعلی)
        return (self.agent_location, self.status[self.agent_location])

    def execute_action(self, action):
        # اعمال تغییرات در محیط بر اساس عملِ عامل
        if action == 'Suck':
            self.status[self.agent_location] = 'Clean'
        elif action == 'Right' and self.agent_location == 'A':
            self.agent_location = 'B'
        elif action == 'Left' and self.agent_location == 'B':
            self.agent_location = 'A'

    def is_done(self):
        # بررسی اینکه آیا تمام اتاق‌ها تمیز شده‌اند یا خیر
        return self.status['A'] == 'Clean' and self.status['B'] == 'Clean'


class TableDrivenAgent:
    def __init__(self):
        self.percept_history = []
        # جدول نگاشت تاریخچه ادراکات به اعمال
        self.table = {
            (('A', 'Clean'),): 'Right',
            (('A', 'Dirty'),): 'Suck',
            (('B', 'Clean'),): 'Left',
            (('B', 'Dirty'),): 'Suck',
            (('A', 'Clean'), ('B', 'Dirty')): 'Suck',
            (('A', 'Dirty'), ('A', 'Clean')): 'Right',
            # ... این جدول در واقعیت باید برای تمام حالت‌های ممکن نوشته شود
        }

    def act(self, percept):
        self.percept_history.append(percept)
        # تبدیل لیست به تاپل برای استفاده به عنوان کلید دیکشنری
        return self.table.get(tuple(self.percept_history), 'NoOp') # NoOp = هیچ کاری نکن


class SimpleReflexAgent:
    def act(self, percept):
        location, status = percept

        # قوانین شرطی (Condition-Action Rules)
        if status == 'Dirty':
            return 'Suck'
        elif location == 'A':
            return 'Right'
        elif location == 'B':
            return 'Left'


class ModelBasedReflexAgent:
    def __init__(self):
        # وضعیت درونی: عامل وضعیت اتاق‌ها را به خاطر می‌سپارد (در ابتدا نامشخص)
        self.model = {'A': 'Unknown', 'B': 'Unknown'}

    def act(self, percept):
        location, status = percept

        # به‌روزرسانی مدل داخلی با ادراک جدید
        self.model[location] = status

        # تصمیم‌گیری بر اساس مدل داخلی
        if status == 'Dirty':
            return 'Suck'
        elif location == 'A':
            # اگر می‌داند اتاق B تمیز است، الکی به راست نمی‌رود
            if self.model['B'] == 'Clean':
                return 'NoOp'
            return 'Right'
        elif location == 'B':
            if self.model['A'] == 'Clean':
                return 'NoOp'
            return 'Left'

class GoalBasedAgent:
    def __init__(self, goal):
        self.goal = goal # مثلا: {'A': 'Clean', 'B': 'Clean'}

    def act(self, percept, current_state):
        # 1. شبیه‌سازی می‌کند که هر عمل چه نتیجه‌ای در محیط دارد (Planning)
        # 2. مسیری که او را به هدف می‌رساند پیدا می‌کند
        # 3. اولین قدم از آن مسیر را برمی‌گرداند
        pass # نیازمند الگوریتم جستجو

class UtilityBasedAgent:
    def __init__(self):
        pass

    def utility_function(self, state):
        # به هر وضعیت یک امتیاز می‌دهد. مثلا هر اتاق تمیز +10 امتیاز، هر حرکت -1 امتیاز انرژی
        return score

    def act(self, percept, current_state):
        # تمام اعمال ممکن را بررسی می‌کند و عملی را انتخاب می‌کند
        # که بالاترین سودمندی (Utility) مورد انتظار را داشته باشد
        pass



def run_agent_in_environment(agent, environment, steps=5):
    print(f"--- Testing {agent.__class__.__name__} ---")
    print(f"Initial State: {environment.status}, Agent at: {environment.agent_location}")

    for step in range(steps):
        if environment.is_done():
            print("Environment is fully clean! Stopping.")
            break

        # 1. عامل محیط را درک می‌کند
        percept = environment.get_percept()

        # 2. عامل تصمیم می‌گیرد
        action = agent.act(percept)

        # 3. عمل در محیط اجرا می‌شود
        environment.execute_action(action)

        print(f"Step {step + 1}: Percept={percept} -> Action={action}")
        print(f"New State: {environment.status}, Agent at: {environment.agent_location}\n")

# ---- اجرای تست ----
# برای تست عامل واکنشی ساده:
env = VacuumEnvironment()
agent = SimpleReflexAgent()

run_agent_in_environment(agent, env, steps=5)
