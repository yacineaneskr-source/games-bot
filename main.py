import discord
from discord import app_commands
from discord.ui import Button, View
import json, os, random, asyncio, string
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = "scores.json"

def load():
    if not os.path.exists(DATA_FILE): return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)

def save(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f: json.dump(data, f, indent=2, ensure_ascii=False)

def add_score(user_id, amount=1):
    data = load()
    uid = str(user_id)
    data[uid] = data.get(uid, 0) + amount
    save(data)
    return data[uid]

def get_score(user_id):
    data = load()
    return data.get(str(user_id), 0)

COLOR = 0x0a2e36

class ConfirmView(View):
    def __init__(self, ctx, target):
        super().__init__(timeout=60)
        self.ctx = ctx
        self.target = target
        self.value = False

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, i: discord.Interaction, b: Button):
        if i.user.id != self.target.id:
            return await i.response.send_message("Not your button", ephemeral=True)
        self.value = True
        for child in self.children:
            child.disabled = True
        await i.response.edit_message(view=self)
        self.stop()

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline(self, i: discord.Interaction, b: Button):
        if i.user.id != self.target.id:
            return await i.response.send_message("Not your button", ephemeral=True)
        self.value = False
        for child in self.children:
            child.disabled = True
        await i.response.edit_message(view=self)
        self.stop()

intents = discord.Intents.default()

class GamesBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents, activity=discord.Activity(type=discord.ActivityType.playing, name="/play | games bot"))
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()

    async def on_ready(self):
        print(f"Ready as {bot.user}")

bot = GamesBot()

# ============================================================
# GAMES
# ============================================================

# ------- ROCK PAPER SCISSORS -------
class RPSView(View):
    def __init__(self, user_id):
        super().__init__(timeout=120)
        self.user_id = user_id
        self.choice = None

    @discord.ui.button(emoji="🪨", style=discord.ButtonStyle.secondary)
    async def rock(self, i: discord.Interaction, b: Button):
        await self._pick(i, "rock")

    @discord.ui.button(emoji="📄", style=discord.ButtonStyle.secondary)
    async def paper(self, i: discord.Interaction, b: Button):
        await self._pick(i, "paper")

    @discord.ui.button(emoji="✂️", style=discord.ButtonStyle.secondary)
    async def scissors(self, i: discord.Interaction, b: Button):
        await self._pick(i, "scissors")

    async def _pick(self, i, choice):
        if i.user.id != self.user_id:
            return await i.response.send_message("Not your game", ephemeral=True)
        self.choice = choice
        for child in self.children:
            child.disabled = True
        bot_choice = random.choice(["rock", "paper", "scissors"])
        emojis = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}
        wins = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
        result = "It's a tie!"
        if wins[choice] == bot_choice:
            result = "You win!"
            add_score(i.user.id, 5)
        elif choice != bot_choice:
            result = "Bot wins!"
        embed = discord.Embed(title="Rock Paper Scissors", color=COLOR)
        embed.add_field(name="You", value=f"{emojis[choice]} {choice}", inline=True)
        embed.add_field(name="Bot", value=f"{emojis[bot_choice]} {bot_choice}", inline=True)
        embed.add_field(name="Result", value=result, inline=False)
        embed.set_footer(text=f"Score: {get_score(i.user.id)}")
        await i.response.edit_message(embed=embed, view=self)
        self.stop()

@bot.tree.command(name="rps", description="Play Rock Paper Scissors against the bot")
async def rps(interaction: discord.Interaction):
    embed = discord.Embed(title="Rock Paper Scissors", description="Choose your move!", color=COLOR)
    embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
    await interaction.response.send_message(embed=embed, view=RPSView(interaction.user.id))

# ------- COIN FLIP -------
@bot.tree.command(name="coinflip", description="Flip a coin")
@app_commands.describe(bet="Heads or tails")
@app_commands.choices(bet=[
    app_commands.Choice(name="Heads", value="heads"),
    app_commands.Choice(name="Tails", value="tails"),
])
async def coinflip(interaction: discord.Interaction, bet: str):
    result = random.choice(["heads", "tails"])
    won = bet == result
    if won: add_score(interaction.user.id, 3)
    embed = discord.Embed(title="Coin Flip", color=COLOR)
    embed.add_field(name="You bet", value=bet.capitalize(), inline=True)
    embed.add_field(name="Result", value=result.capitalize(), inline=True)
    embed.add_field(name="Outcome", value="You won! 🎉" if won else "You lost! 😢", inline=False)
    embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
    await interaction.response.send_message(embed=embed)

# ------- DICE -------
@bot.tree.command(name="dice", description="Roll a dice")
@app_commands.describe(sides="Number of sides (default: 6)")
async def dice(interaction: discord.Interaction, sides: int = 6):
    result = random.randint(1, sides)
    add_score(interaction.user.id, 1)
    dice_emoji = {1:"1️⃣",2:"2️⃣",3:"3️⃣",4:"4️⃣",5:"5️⃣",6:"6️⃣"}
    emoji = dice_emoji.get(result, f"🎲")
    embed = discord.Embed(title="🎲 Dice Roll", description=f"You rolled **{result}** {emoji}", color=COLOR)
    embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
    await interaction.response.send_message(embed=embed)

# ------- SLOTS -------
@bot.tree.command(name="slots", description="Play the slot machine")
async def slots(interaction: discord.Interaction):
    emojis = ["🍒", "🍋", "🍊", "🍇", "💎", "7️⃣", "⭐"]
    r1, r2, r3 = random.choices(emojis, k=3)
    won = r1 == r2 == r3
    if won: add_score(interaction.user.id, 20)
    else: add_score(interaction.user.id, -1)
    embed = discord.Embed(title="🎰 Slot Machine", color=COLOR)
    embed.add_field(name="Result", value=f"`[ {r1} | {r2} | {r3} ]`", inline=False)
    if won: embed.add_field(name="JACKPOT!", value="You won 20 points! 🎉", inline=False)
    embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
    await interaction.response.send_message(embed=embed)

# ------- GUESS THE NUMBER -------
@bot.tree.command(name="guess", description="Guess a number between 1-100")
async def guess(interaction: discord.Interaction):
    number = random.randint(1, 100)
    embed = discord.Embed(title="🔢 Guess the Number", description="I'm thinking of a number between 1-100. Guess in chat!", color=COLOR)
    embed.set_footer(text="You have 5 attempts")
    await interaction.response.send_message(embed=embed)
    def check(m):
        return m.author.id == interaction.user.id and m.channel.id == interaction.channel.id and m.content.isdigit()
    for attempt in range(5, 0, -1):
        try:
            msg = await bot.wait_for("message", check=check, timeout=60)
            guess_num = int(msg.content)
            if guess_num < 1 or guess_num > 100:
                await msg.reply("Between 1-100 only!")
                continue
            if guess_num == number:
                embed = discord.Embed(title="🎉 Correct!", description=f"The number was **{number}**! You got it in {6-attempt} attempt(s)!", color=COLOR)
                add_score(interaction.user.id, 10)
                embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
                await msg.reply(embed=embed)
                return
            elif guess_num < number:
                await msg.reply("⬆️ Higher!")
            else:
                await msg.reply("⬇️ Lower!")
        except asyncio.TimeoutError:
            embed = discord.Embed(title="⏰ Time's up!", description=f"The number was **{number}**", color=COLOR)
            await interaction.followup.send(embed=embed)
            return
    embed = discord.Embed(title="❌ Out of attempts!", description=f"The number was **{number}**", color=COLOR)
    await interaction.channel.send(embed=embed)

# ------- TRIVIA -------
trivia_questions = [
    {"q":"What is the capital of France?", "a":["Paris"]},
    {"q":"What planet is known as the Red Planet?", "a":["Mars"]},
    {"q":"What is the largest ocean?", "a":["Pacific", "Pacific Ocean"]},
    {"q":"What year did WWII end?", "a":["1945"]},
    {"q":"What is the fastest land animal?", "a":["Cheetah"]},
    {"q":"How many bones are in the human body?", "a":["206"]},
    {"q":"What language is this bot written in?", "a":["Python"]},
    {"q":"What is the square root of 144?", "a":["12"]},
    {"q":"Which element has the symbol 'Fe'?", "a":["Iron"]},
    {"q":"What is the tallest mountain?", "a":["Everest", "Mount Everest"]},
]

@bot.tree.command(name="trivia", description="Answer a trivia question")
async def trivia(interaction: discord.Interaction):
    q = random.choice(trivia_questions)
    embed = discord.Embed(title="🧠 Trivia", description=q["q"], color=COLOR)
    embed.set_footer(text="Answer in chat! (20 seconds)")
    await interaction.response.send_message(embed=embed)
    def check(m):
        return m.author.id == interaction.user.id and m.channel.id == interaction.channel.id
    try:
        msg = await bot.wait_for("message", check=check, timeout=20)
        if msg.content.strip().lower() in [a.lower() for a in q["a"]]:
            embed = discord.Embed(title="✅ Correct!", color=COLOR)
            add_score(interaction.user.id, 5)
            embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
        else:
            embed = discord.Embed(title="❌ Wrong!", description=f"Answer: **{q['a'][0]}**", color=COLOR)
        await msg.reply(embed=embed)
    except asyncio.TimeoutError:
        embed = discord.Embed(title="⏰ Time's up!", description=f"Answer: **{q['a'][0]}**", color=COLOR)
        await interaction.followup.send(embed=embed)

# ------- XO (TIC TAC TOE) -------
class XOButton(Button):
    def __init__(self, row, col):
        super().__init__(label="\u200b", style=discord.ButtonStyle.secondary, custom_id=f"xo_{row}_{col}", row=row)
        self.row = row
        self.col = col
        self.val = None

    async def callback(self, i):
        view = self.view
        if i.user.id != view.current_player:
            return await i.response.send_message("Not your turn!", ephemeral=True)
        if self.val is not None:
            return await i.response.send_message("Already taken!", ephemeral=True)
        mark = "❌" if view.turn else "⭕"
        self.val = mark
        self.label = mark
        self.disabled = True
        self.style = discord.ButtonStyle.danger if view.turn else discord.ButtonStyle.success
        view.turn = not view.turn
        players = list(view.players.keys())
        view.current_player = players[1] if view.current_player == players[0] else players[0]
        winner = view.check_winner()
        if winner:
            for child in view.children:
                child.disabled = True
            if winner == "tie":
                embed = discord.Embed(title="🤝 It's a tie!", color=COLOR)
            else:
                w = "❌" if winner == "❌" else "⭕"
                pid = view.players[w]
                add_score(pid, 15)
                embed = discord.Embed(title=f"🎉 {w} wins!", description=f"<@{pid}>", color=COLOR)
            await i.response.edit_message(embed=embed, view=view)
            view.stop()
        else:
            embed = discord.Embed(title="Tic Tac Toe", description=f"**<@{view.current_player}>**'s turn", color=COLOR)
            await i.response.edit_message(embed=embed, view=view)

class XOView(View):
    def __init__(self, p1, p2):
        super().__init__(timeout=120)
        self.players = {"❌": p1, "⭕": p2}
        self.turn = True  # True = X, False = O
        self.current_player = p1
        self.board = [[None]*3 for _ in range(3)]
        for r in range(3):
            for c in range(3):
                self.add_item(XOButton(r, c))

    def check_winner(self):
        b = [[c.val if c.val else "" for c in self.children[r*3:(r+1)*3]] for r in range(3)]
        lines = b + [[b[r][c] for r in range(3)] for c in range(3)] + [[b[i][i] for i in range(3)], [b[i][2-i] for i in range(3)]]
        for line in lines:
            if line[0] and line[0] == line[1] == line[2]:
                return line[0]
        if all(c.val for c in self.children):
            return "tie"
        return None

@bot.tree.command(name="xo", description="Play Tic Tac Toe with someone")
@app_commands.describe(opponent="Your opponent")
async def xo(interaction: discord.Interaction, opponent: discord.Member):
    if opponent.id == interaction.user.id:
        return await interaction.response.send_message("Can't play with yourself!", ephemeral=True)
    if opponent.bot:
        return await interaction.response.send_message("Can't play with bots!", ephemeral=True)
    embed = discord.Embed(title="Tic Tac Toe", description=f"<@{opponent.id}>, do you accept?", color=COLOR)
    view = ConfirmView(interaction, opponent)
    await interaction.response.send_message(embed=embed, view=view)
    await view.wait()
    if view.value:
        embed = discord.Embed(title="Tic Tac Toe", description=f"**<@{interaction.user.id}>**'s turn (❌)", color=COLOR)
        await interaction.edit_original_response(embed=embed, view=XOView(interaction.user.id, opponent.id))
    else:
        embed = discord.Embed(title="Declined ❌", color=COLOR)
        await interaction.edit_original_response(embed=embed, view=None)

# ------- FAST TYPE -------
@bot.tree.command(name="fasttype", description="Type the sentence as fast as you can")
async def fasttype(interaction: discord.Interaction):
    sentences = [
        "The quick brown fox jumps over the lazy dog",
        "Python is a powerful programming language",
        "Discord bots are fun to create",
        "Coding is a superpower",
        "Practice makes perfect",
    ]
    text = random.choice(sentences)
    embed = discord.Embed(title="⌨️ Fast Type", description=f"Type this in chat:\n```{text}```", color=COLOR)
    embed.set_footer(text="You have 15 seconds!")
    await interaction.response.send_message(embed=embed)
    def check(m):
        return m.author.id == interaction.user.id and m.channel.id == interaction.channel.id
    try:
        start = datetime.now()
        msg = await bot.wait_for("message", check=check, timeout=15)
        elapsed = (datetime.now() - start).total_seconds()
        if msg.content.strip().lower() == text.lower():
            points = max(1, int(10 - elapsed))
            add_score(interaction.user.id, points)
            embed = discord.Embed(title="✅ Perfect!", description=f"Time: {elapsed:.1f}s\n+{points} points", color=COLOR)
        else:
            embed = discord.Embed(title="❌ Wrong!", description=f"You made a typo :(", color=COLOR)
        embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
        await msg.reply(embed=embed)
    except asyncio.TimeoutError:
        embed = discord.Embed(title="⏰ Time's up!", color=COLOR)
        await interaction.followup.send(embed=embed)

# ------- ROULETTE -------
@bot.tree.command(name="roulette", description="Spin the roulette wheel")
@app_commands.describe(bet="Choose red, black, or green")
@app_commands.choices(bet=[
    app_commands.Choice(name="Red 🔴", value="red"),
    app_commands.Choice(name="Black ⚫", value="black"),
    app_commands.Choice(name="Green 🟢", value="green"),
])
async def roulette(interaction: discord.Interaction, bet: str):
    colors = {"red": ["🔴", 1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36],
              "black": ["⚫", 2,4,6,8,10,11,13,15,17,20,22,24,26,28,29,31,33,35],
              "green": ["🟢", 0]}
    result_num = random.randint(0, 36)
    result_color = "green"
    for c, v in colors.items():
        if result_num in v[1:]:
            result_color = c
            break
    won = bet == result_color
    payout = {"red": 2, "black": 2, "green": 14}
    points = payout[bet] if won else -2
    add_score(interaction.user.id, points)
    embed = discord.Embed(title="🎰 Roulette", color=COLOR)
    embed.add_field(name="Your bet", value=bet.capitalize(), inline=True)
    embed.add_field(name="Result", value=f"{result_num} {colors[result_color][0]}", inline=True)
    embed.add_field(name="Outcome", value=f"Won {points} points! 🎉" if won else f"Lost {abs(points)} points", inline=False)
    embed.set_footer(text=f"Score: {get_score(interaction.user.id)}")
    await interaction.response.send_message(embed=embed)

# ------- LEADERBOARD -------
@bot.tree.command(name="leaderboard", description="Show the top players")
@app_commands.describe(page="Page number")
async def leaderboard(interaction: discord.Interaction, page: int = 1):
    data = load()
    if not data:
        return await interaction.response.send_message(embed=discord.Embed(title="Leaderboard", description="No data yet!", color=COLOR))
    sorted_players = sorted(data.items(), key=lambda x: x[1], reverse=True)
    per_page = 10
    total_pages = (len(sorted_players) + per_page - 1) // per_page
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    chunk = sorted_players[start:start+per_page]
    embed = discord.Embed(title="🏆 Leaderboard", color=COLOR)
    for i, (uid, score) in enumerate(chunk, start=start+1):
        medal = {1:"🥇",2:"🥈",3:"🥉"}.get(i, f"{i}.")
        try:
            user = await bot.fetch_user(int(uid))
            name = user.display_name
        except:
            name = uid
        embed.add_field(name=f"{medal} {name}", value=f"{score} pts", inline=False)
    embed.set_footer(text=f"Page {page}/{total_pages}")
    await interaction.response.send_message(embed=embed)

# ------- SCORE -------
@bot.tree.command(name="score", description="Check your score")
async def score(interaction: discord.Interaction):
    s = get_score(interaction.user.id)
    embed = discord.Embed(title="📊 Your Score", description=f"**{s}** points", color=COLOR)
    await interaction.response.send_message(embed=embed)

# ------- PLAY COMMAND (game menu) -------
class GameSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Rock Paper Scissors", emoji="🪨", value="rps", description="Play RPS against the bot"),
            discord.SelectOption(label="Coin Flip", emoji="🪙", value="coinflip", description="Heads or tails"),
            discord.SelectOption(label="Dice Roll", emoji="🎲", value="dice", description="Roll a dice"),
            discord.SelectOption(label="Slots", emoji="🎰", value="slots", description="Play the slot machine"),
            discord.SelectOption(label="Trivia", emoji="🧠", value="trivia", description="Answer a trivia question"),
            discord.SelectOption(label="Fast Type", emoji="⌨️", value="fasttype", description="Type fast challenge"),
            discord.SelectOption(label="Roulette", emoji="🎡", value="roulette", description="Spin the roulette"),
            discord.SelectOption(label="Tic Tac Toe", emoji="❌", value="xo", description="Play XO with a friend"),
        ]
        super().__init__(placeholder="Choose a game...", min_values=1, max_values=1, options=options)

    async def callback(self, i):
        await i.response.defer()
        cmd_map = {
            "rps": rps,
            "coinflip": coinflip,
            "dice": dice,
            "slots": slots,
            "trivia": trivia,
            "fasttype": fasttype,
            "roulette": roulette,
            "xo": xo,
        }
        cmd = cmd_map.get(self.values[0])
        if cmd:
            await cmd.callback(i)

class GameMenuView(View):
    def __init__(self):
        super().__init__(timeout=180)
        self.add_item(GameSelect())

@bot.tree.command(name="play", description="Open the game menu")
async def play(interaction: discord.Interaction):
    embed = discord.Embed(title="🎮 Game Menu", description="Select a game from the dropdown below!", color=COLOR)
    embed.set_footer(text=f"Your score: {get_score(interaction.user.id)}")
    await interaction.response.send_message(embed=embed, view=GameMenuView())

token = os.getenv("TOKEN")
if not token:
    raise RuntimeError("TOKEN environment variable not set")
bot.run(token)
