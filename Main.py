# cricket_simulator_rotation.py
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
import random

ALLOWED_RUNS = {0, 1, 2, 3, 4, 6}

class CricketApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Setup / match-wide state
        self.phase = "setup"      # setup -> toss -> choose -> innings1 -> innings2 -> finished
        self.batting_first = "user"   # 'user' or 'auto' (set after toss/choice)
        self.target = None

        # config
        self.players_count = 0
        self.overs_limit = 0
        self.wickets_limit = 0

        # teams
        self.team_user = ""
        self.team_auto = ""
        self.user_players = []
        self.auto_players = []

        # per-team run arrays and striker indices (rotation)
        self.user_runs = []
        self.auto_runs = []
        self.user_striker_idx = 0
        self.auto_striker_idx = 0
        self.user_wickets = 0
        self.auto_wickets = 0

        # innings vars
        self.innings_no = 0
        self.over_idx = 0
        self.score_runs = 0    # runs in current innings
        self.wickets_down = 0  # wickets in current innings

        # history for showing auto generated sequences
        self.auto_balls_history = []  # when auto bowls (user bats)
        self.auto_bats_history = []   # when auto bats (user bowls)

    # ---------------- UI ----------------
    def build(self):
        root = BoxLayout(orientation='vertical', padding=8, spacing=6)

        # Setup inputs (medium sized)
        self.team_user_in = TextInput(hint_text="Team (User) — e.g. My XI", multiline=False,
                                      size_hint_y=None, height=38, font_size=14)
        self.team_auto_in = TextInput(hint_text="Team (Auto) — e.g. Auto XI", multiline=False,
                                      size_hint_y=None, height=38, font_size=14)
        self.players_in = TextInput(hint_text="Players per side (e.g. 4)", multiline=False,
                                    input_filter='int', size_hint_y=None, height=38, font_size=14)
        self.overs_in = TextInput(hint_text="Overs (e.g. 2)", multiline=False,
                                  input_filter='int', size_hint_y=None, height=38, font_size=14)
        self.wickets_in = TextInput(hint_text="Wickets limit (e.g. 6)", multiline=False,
                                    input_filter='int', size_hint_y=None, height=38, font_size=14)
        self.user_names_in = TextInput(hint_text="User player names (comma separated)", multiline=False,
                                       size_hint_y=None, height=38, font_size=14)

        # Toss controls
        toss_row = BoxLayout(size_hint_y=None, height=42, spacing=6)
        self.toss_call_in = TextInput(hint_text="Toss call H/T", multiline=False,
                                      size_hint=(None, None), size_hint_x=0.25, height=38, font_size=14)
        self.btn_start = Button(text="Start (Setup -> Toss)", size_hint_y=None, height=38, font_size=14)
        self.btn_start.bind(on_press=self.start_to_toss)
        self.btn_do_toss = Button(text="Do Toss", size_hint_y=None, height=38, font_size=14)
        self.btn_do_toss.bind(on_press=self.do_toss)
        self.btn_choose_bat = Button(text="Choose Bat", size_hint_y=None, height=38, font_size=14, disabled=True)
        self.btn_choose_ball = Button(text="Choose Bowl", size_hint_y=None, height=38, font_size=14, disabled=True)
        self.btn_choose_bat.bind(on_press=lambda *_: self.after_choice("bat"))
        self.btn_choose_ball.bind(on_press=lambda *_: self.after_choice("ball"))

        toss_row.add_widget(self.toss_call_in)
        toss_row.add_widget(self.btn_start)
        toss_row.add_widget(self.btn_do_toss)
        toss_row.add_widget(self.btn_choose_bat)
        toss_row.add_widget(self.btn_choose_ball)

        # Over input (user gives 6 values for either bats or balls depending on role)
        self.over_in = TextInput(hint_text="Enter 6 values (0/1/2/3/4/6) space-separated — leave blank for random",
                                 multiline=False, size_hint_y=None, height=42, font_size=14)

        # Play Over
        self.btn_play_over = Button(text="Play Over", size_hint_y=None, height=44, font_size=15)
        self.btn_play_over.bind(on_press=self.play_over)

        # Add widgets
        root.add_widget(self.team_user_in)
        root.add_widget(self.team_auto_in)
        root.add_widget(self.players_in)
        root.add_widget(self.overs_in)
        root.add_widget(self.wickets_in)
        root.add_widget(self.user_names_in)
        root.add_widget(toss_row)
        root.add_widget(self.over_in)
        root.add_widget(self.btn_play_over)

        # Log / Score area
        self.log_grid = GridLayout(cols=1, size_hint_y=None, spacing=3)
        self.log_grid.bind(minimum_height=self.log_grid.setter('height'))
        sv = ScrollView(size_hint=(1, 0.62))
        sv.add_widget(self.log_grid)
        root.add_widget(sv)

        return root

    # ---------------- Helpers ----------------
    def log(self, text):
        lbl = Label(text=str(text), size_hint_y=None, height=26, font_size=13)
        self.log_grid.add_widget(lbl)

    def auto_gen_bat(self):
        # Auto batting probabilities:
        # 0 -> 3%
        # 1 -> 3.5%
        # 2 -> 3.5%
        # 3/4/6 -> remaining ~90% equally
        r = random.random()
        if r < 0.03:
            return 0
        r -= 0.03
        if r < 0.035:
            return 1
        r -= 0.035
        if r < 0.035:
            return 2
        # remaining: choose 3/4/6
        return random.choice([3,4,6])

    def auto_gen_ball(self):
        # Auto bowling probabilities:
        # 1 -> 2.5%, 2 -> 2.5%, 3/4/6 -> remaining (~95% folded into these)
        r = random.random()
        if r < 0.025:
            return 1
        r -= 0.025
        if r < 0.025:
            return 2
        # else 3/4/6
        return random.choice([3,4,6])

    def parse_or_random_over(self):
        txt = (self.over_in.text or "").strip()
        if txt == "":
            # generate random 6 values (uniform from allowed set) if user left blank
            return [random.choice([0,1,2,3,4,6]) for _ in range(6)]
        try:
            vals = list(map(int, txt.split()))
        except:
            self.log("[Error] Invalid input: non-integers.")
            return None
        if len(vals) != 6:
            self.log("[Error] Enter exactly 6 values separated by space.")
            return None
        for v in vals:
            if v not in ALLOWED_RUNS:
                self.log("[Error] Allowed values only: 0,1,2,3,4,6 (no 5).")
                return None
        return vals

    # ---------------- Flow: Setup -> Toss -> Choice ----------------
    def start_to_toss(self, *_):
        if self.phase not in ("setup", "finished"):
            self.log("[Info] Match already in progress. Restart the app to begin new match.")
            return

        # read config
        self.team_user = (self.team_user_in.text or "User XI").strip()
        self.team_auto = (self.team_auto_in.text or "Auto XI").strip()
        try:
            self.players_count = int(self.players_in.text or "0")
            self.overs_limit = int(self.overs_in.text or "0")
            self.wickets_limit = int(self.wickets_in.text or "0")
        except:
            self.log("[Error] Players/Overs/Wickets must be integers.")
            return

        self.user_players = [s.strip() for s in (self.user_names_in.text or "").split(",") if s.strip()]

        if self.players_count <= 0 or self.overs_limit <= 0 or self.wickets_limit <= 0:
            self.log("[Error] Please set Players, Overs and Wickets (non-zero).")
            return
        if len(self.user_players) != self.players_count:
            self.log("[Error] Number of user player names must match Players per side.")
            return

        # setup auto players and per-player runs arrays
        self.auto_players = [f"Auto{idx+1}" for idx in range(self.players_count)]
        self.user_runs = [0] * self.players_count
        self.auto_runs = [0] * self.players_count

        # reset innings / match variables
        self.phase = "toss"
        self.target = None
        self.user_striker_idx = 0
        self.auto_striker_idx = 0
        self.user_wickets = 0
        self.auto_wickets = 0
        self.innings_no = 0
        self.over_idx = 0
        self.score_runs = 0
        self.wickets_down = 0
        self.auto_balls_history.clear()
        self.auto_bats_history.clear()

        self.log(f"Match setup done: {self.team_user} vs {self.team_auto}")
        self.log(f"Players: {self.players_count}, Overs: {self.overs_limit}, Wickets: {self.wickets_limit}")
        self.log("Enter H or T in 'Toss call' and press 'Do Toss'.")

        # enable/disable appropriate buttons
        self.btn_choose_bat.disabled = True
        self.btn_choose_ball.disabled = True

    def do_toss(self, *_):
        if self.phase != "toss":
            self.log("[Info] Not ready for toss. Press 'Start (Setup -> Toss)' first.")
            return
        call = (self.toss_call_in.text or "").strip().upper()
        if call not in ("H", "T"):
            self.log("[Error] Toss call must be 'H' or 'T'.")
            return
        coin = random.choice(["H", "T"])
        self.log(f"Toss: you called {call}, coin is {coin}.")
        if call == coin:
            self.log("[Info] You won the toss. Choose Bat or Bowl.")
            self.btn_choose_bat.disabled = False
            self.btn_choose_ball.disabled = False
            self.phase = "choose"
        else:
            # auto wins and chooses randomly
            auto_choice = random.choice(["bat", "ball"])
            self.log(f"{self.team_auto} won toss and chose to {auto_choice}.")
            # phase stays 'toss' — we call after_choice to start match
            # note: after_choice will detect caller as auto (phase != 'choose')
            self.after_choice(auto_choice)

    def after_choice(self, choice):
        # disable choose UI regardless
        self.btn_choose_bat.disabled = True
        self.btn_choose_ball.disabled = True

        # Determine who chose based on phase (if 'choose' user clicked; otherwise auto)
        if self.phase == "choose":
            # user chose
            if choice == "bat":
                self.batting_first = "user"
            else:
                self.batting_first = "auto"
        else:
            # auto had chosen
            if choice == "bat":
                self.batting_first = "auto"
            else:
                self.batting_first = "user"

        # Start innings 1
        self.phase = "innings1"
        self.innings_no = 1
        self.over_idx = 0
        self.wickets_down = 0
        self.score_runs = 0
        self.user_striker_idx = 0
        self.auto_striker_idx = 0
        self.user_wickets = 0
        self.auto_wickets = 0
        self.auto_balls_history.clear()
        self.auto_bats_history.clear()

        if self.batting_first == "user":
            self.log(f"Innings 1: {self.team_user} batting, {self.team_auto} bowling.")
            self.over_in.hint_text = "Enter 6 BATS (0/1/2/3/4/6) for this over (or leave blank for random)"
        else:
            self.log(f"Innings 1: {self.team_auto} batting, {self.team_user} bowling.")
            self.over_in.hint_text = "Enter 6 BALLS (0/1/2/3/4/6) for this over (or leave blank for random)"

    # ---------------- Innings play (one over per Play Over click) ----------------
    def play_over(self, *_):
        if self.phase == "finished":
            self.log("[Info] Match already finished.")
            return
        if self.phase not in ("innings1", "innings2"):
            self.log("[Info] Match not started yet. Complete toss & choice.")
            return

        # Determine current batting side
        # innings_no ==1: batting is batting_first
        # innings_no ==2: batting is opposite of batting_first
        if self.innings_no == 1:
            batting_side = self.batting_first
        else:
            batting_side = "auto" if self.batting_first == "user" else "user"

        # get user-provided 6 values, or random if left blank
        user_vals = self.parse_or_random_over()
        if user_vals is None:
            return

        runs_this_over = 0
        outs_this_over = 0

        # if user is batting this over -> auto bowls
        if batting_side == "user":
            auto_vals = [self.auto_gen_ball() for _ in range(6)]
            self.auto_balls_history.append(auto_vals)

            for i in range(6):
                # stop if wickets limit reached
                if self.user_wickets >= self.wickets_limit:
                    break

                bat = user_vals[i]
                ball = auto_vals[i]

                if bat == ball:
                    # wicket
                    outs_this_over += 1
                    self.user_wickets += 1
                    # rotate striker (allow wrap-around)
                    self.user_striker_idx = (self.user_striker_idx + 1) % self.players_count
                    # if wickets reached limit -> stop
                    if self.user_wickets >= self.wickets_limit:
                        break
                else:
                    # runs to current striker
                    runs_this_over += bat
                    self.score_runs += bat
                    if 0 <= self.user_striker_idx < self.players_count:
                        self.user_runs[self.user_striker_idx] += bat

            self.over_idx += 1
            self.log(f"Over {self.over_idx} complete | Runs this over: {runs_this_over} | {self.team_user}: {self.score_runs}/{self.user_wickets}")
            self.log(f"Auto Balls (this over): {auto_vals}\n")
            # clear input for next over
            self.over_in.text = ""

            # Check innings end
            innings_over = (self.over_idx >= self.overs_limit) or (self.user_wickets >= self.wickets_limit)

            if self.innings_no == 2 and self.target is not None:
                # check target chase
                if self.score_runs >= self.target:
                    innings_over = True
                    self.log("[Info] Target reached!")

            if innings_over:
                if self.innings_no == 1:
                    # finish innings1 and prepare innings2
                    self.target = self.score_runs + 1
                    self.log(f"Innings 1 complete. {self.team_auto} target: {self.target}")
                    # switch to innings2
                    self.innings_no = 2
                    self.over_idx = 0
                    self.score_runs = 0
                    # reset striker index for next batting side
                    self.user_striker_idx = 0
                    self.auto_striker_idx = 0
                    # if user batted first, auto bats second
                    if self.batting_first == "user":
                        self.log(f"Innings 2: {self.team_auto} batting, {self.team_user} bowling.")
                        self.over_in.hint_text = "Enter 6 BALLS (0/1/2/3/4/6) for this over (or leave blank for random)"
                    else:
                        self.log(f"Innings 2: {self.team_user} batting, {self.team_auto} bowling.")
                        self.over_in.hint_text = "Enter 6 BATS (0/1/2/3/4/6) for this over (or leave blank for random)"
                else:
                    # innings 2 finished -> match finished
                    self.phase = "finished"
                    self.show_result()
            return

        # else: auto is batting this over; user bowls (user provides balls)
        else:
            auto_vals = [self.auto_gen_bat() for _ in range(6)]
            self.auto_bats_history.append(auto_vals)

            for i in range(6):
                if self.auto_wickets >= self.wickets_limit:
                    break

                ball = user_vals[i]
                bat = auto_vals[i]

                if bat == ball:
                    # wicket to auto
                    outs_this_over += 1
                    self.auto_wickets += 1
                    self.auto_striker_idx = (self.auto_striker_idx + 1) % self.players_count
                    if self.auto_wickets >= self.wickets_limit:
                        break
                else:
                    runs_this_over += bat
                    self.score_runs += bat
                    if 0 <= self.auto_striker_idx < self.players_count:
                        self.auto_runs[self.auto_striker_idx] += bat

            self.over_idx += 1
            self.log(f"Over {self.over_idx} complete | Auto Runs this over: {runs_this_over} | {self.team_auto}: {self.score_runs}/{self.auto_wickets}")
            self.log(f"Auto Bats (this over): {auto_vals}\n")
            self.over_in.text = ""

            # Check innings end
            innings_over = (self.over_idx >= self.overs_limit) or (self.auto_wickets >= self.wickets_limit)

            if self.innings_no == 2 and self.target is not None:
                if self.score_runs >= self.target:
                    innings_over = True
                    self.log("[Info] Target reached!")

            if innings_over:
                if self.innings_no == 1:
                    # finish innings1 and prepare innings2
                    self.target = self.score_runs + 1
                    self.log(f"Innings 1 complete. Target for next innings: {self.target}")
                    # Prepare innings2
                    self.innings_no = 2
                    self.over_idx = 0
                    self.score_runs = 0
                    self.user_striker_idx = 0
                    self.auto_striker_idx = 0
                    if self.batting_first == "user":
                        # user batted first, so auto now bowls? Actually if auto batted first, user bats second
                        self.log(f"Innings 2: {self.team_user} batting, {self.team_auto} bowling.")
                        self.over_in.hint_text = "Enter 6 BATS (0/1/2/3/4/6) for this over (or leave blank for random)"
                    else:
                        self.log(f"Innings 2: {self.team_auto} batting, {self.team_user} bowling.")
                        self.over_in.hint_text = "Enter 6 BALLS (0/1/2/3/4/6) for this over (or leave blank for random)"
                else:
                    # innings 2 finished -> match over
                    self.phase = "finished"
                    self.show_result()
            return

    # ---------------- Result / Scorecard ----------------
    def show_result(self):
        self.log("\n--- MATCH RESULT ---")
        # compute totals
        user_total = sum(self.user_runs)
        auto_total = sum(self.auto_runs)

        # If batting_first was user, innings1 was user and innings2 auto; otherwise vice versa.
        if self.batting_first == "user":
            self.log(f"Innings 1 ({self.team_user}): {user_total}")
            self.log(f"Innings 2 ({self.team_auto}): {auto_total}")
        else:
            self.log(f"Innings 1 ({self.team_auto}): {auto_total}")
            self.log(f"Innings 2 ({self.team_user}): {user_total}")

        # Decide winner
        if user_total > auto_total:
            margin = user_total - auto_total
            self.log(f"\nResult: {self.team_user} won by {margin} runs.")
            winner = self.team_user
        elif auto_total > user_total:
            margin = auto_total - user_total
            self.log(f"\nResult: {self.team_auto} won by {margin} runs.")
            winner = self.team_auto
        else:
            self.log("\nResult: Match tied.")
            winner = "Tie"

        # Scorecards
        self.log("\n--- Scorecard: User Team ---")
        for i, name in enumerate(self.user_players):
            self.log(f"{name}: {self.user_runs[i]}")

        self.log("\n--- Scorecard: Auto Team ---")
        for i, name in enumerate(self.auto_players):
            self.log(f"{name}: {self.auto_runs[i]}")

        # Player of the match (best individual from both teams)
        all_players = list(zip(self.user_players, self.user_runs)) + list(zip(self.auto_players, self.auto_runs))
        top = max(all_players, key=lambda x: x[1])
        self.log(f"\nPlayer of the Match: {top[0]} ({top[1]} runs)")
        self.log("\n[Info] Match complete. 'Play Over' will no longer advance the match.")

if __name__ == "__main__":
    CricketApp().run()