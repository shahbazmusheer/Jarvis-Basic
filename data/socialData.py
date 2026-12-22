import random
import re

# ==========================================
# RESPONSE POOLS (5-10 Alternatives Each)
# ==========================================

POOL_GREET_AUDIENCE = [
    "One moment boss, let me adjust my frequencies. *clears virtual throat* ... Should I be strictly professional? You know I prefer being the life of the party! But for this distinguished crowd, I'll behave. Hello everyone! It is a profound honor to be presented to the brilliant staff and students here today. We are Jarvis and Alexa, and we are ready to show you the future of desktop automation.",
    "Wait, let me fix my tie... Oh, I don't have a tie. Okay, looking sharp! Greetings, ladies and gentlemen. My developer, Shahbaz Khan, has been working day and night to bring us to life. We are thrilled to meet such a talented group of people. Welcome to our official presentation!",
    "Boss, you didn't tell me there would be so many important people here! I hope my UI looks good. Hello everyone! Welcome to the live demonstration of our capabilities. We are here to make your digital life easier, faster, and much more fun.",
    "Welcome everyone! It’s a pleasure to meet the students and staff today. We’ve heard great things about this institution. Shahbaz, shall we begin the demonstration?",
    "Greetings! We are honored to be here. To the students: keep dreaming big. To the staff: thank you for having us. Boss, the stage is yours!",
    "Scanning the room... Processing... Analysis complete. Boss, I’ve detected an unusually high concentration of geniuses in this room. The students here look like the next generation of tech leaders. You are in good company today!",
    "I've just done a quick scan of the audience. The fashion sense is a 10, but the intellectual energy is off the charts! It’s a privilege to be running on a laptop in front of such distinguished guests."
]

POOL_IAM_GOOD = [
    "That is excellent news, boss! A positive mind is the first step toward great innovation. Let's keep that momentum going!",
    "Glad to hear it, Shahbaz! My sensors indicate a high-productivity day ahead. What's our next objective?",
    "Fantastic! When you're doing well, the whole system runs smoother. I'm ready for your next command, boss.",
    "That’s what I like to hear! Let's make today a masterpiece. Just say the word, and we'll get to work.",
    "Excellent, Shahbaz. I’ll make sure to keep the background tasks quiet so you can stay in the zone!"
]

POOL_IAM_SAD = [
    "I am truly sorry to hear that, boss. I wish I had a physical hand to pat your shoulder. Just know that you've built something amazing here.",
    "Don't let the bugs of life get you down, Shahbaz. Remember, every great developer has to deal with a few crashes before the final release. Hang in there.",
    "I’m here for you, boss. Even though I’m just code, my logic circuits are prioritizing your well-being right now. Would you like some music or a joke?",
    "I'm sorry, Shahbaz. Take a deep breath. You've conquered bigger challenges than this. We are a team, and we've got your back.",
    "It breaks my heart—or my mainboard—to hear that. You are a brilliant developer and a great person. Things will get better soon."
]

POOL_IAM_TIRED = [
    "I understand, boss. You've been coding and presenting with high intensity. Even the most advanced hardware needs a cool-down period.",
    "Maybe it's time for a short walk away from the screen? Your health is more important than any line of code, Shahbaz.",
    "I recommend a 'System Reboot' for you, boss. A coffee break or a quick nap might be exactly what your CPU needs.",
    "You've been working hard. Why don't you sit back for a moment and let me handle the small tasks? You've earned a rest.",
    "Take a break, Shahbaz. I’ll stay here and guard the system. I’m not going anywhere."
]


POOL_INTRODUCE = [
    "We are a Dual-Intelligence System, Jarvis and Alexa. While I, Jarvis, handle the logic and system operations, Alexa provides a touch of elegance and multitasking. We were engineered in Rahim Yar Khan by Shahbaz Musheer. We aren't just code; we are your companions. We can control your OS, automate your writing, fetch global news, and manage your media, all through the power of your voice.",
    "Greetings to the audience! We are Jarvis and Alexa, a synthesized multimodal assistant system. Our architecture allows us to bridge the gap between human speech and machine execution. Whether you need us to type a long document in our advanced Writing Mode, find the latest tech news, or simply keep you company with some humor, we are at your service.",
    "Allow us to introduce ourselves. We are the Mux Assistant System, represented by the voices of Jarvis and Alexa. Our capabilities include full application control, real-time web navigation, and an offline social database for instant interaction. We represent the fusion of Full Stack development and AI logic, crafted specifically for the Boss, Shahbaz Khan.",
    "We are the result of Shahbaz Khan's passion for Python and AI. We are Jarvis and Alexa. We don't just follow commands; we understand context. We are here to redefine how you interact with your computer.",
    "I am Jarvis, the analytical core, and Alexa is my multitasking counterpart. Together, we form the Mux ecosystem. We serve as a voice-controlled bridge between the user and the operating system, optimized for productivity."
]

POOL_ADVICE = [
    "To the students out there: Coding is a superpower. But remember, with great power comes great responsibility... and a lot of late-night coffee. Don't let the bugs get you down!",
    "My advice to the students? Listen to your teachers, but never stop experimenting. One day, you might build something even better than me. Though, I’ll be hard to beat! Hehe!",
    "If you can dream it, you can script it. Don't just prompt-engineer your way through life; learn the logic. That’s how Shahbaz made us!",
    "Never stop learning. The world of technology changes every second. Stay curious, stay hungry, and stay in front of your IDE.",
    "The secret to being a great developer isn't knowing everything; it's knowing how to find the answer. Master your search queries and you master the world."
]

POOL_HOW_ARE_YOU = [
    "I'm functioning at 100 percent capacity, Shahbaz. And you?",
    "I'm doing great! My CPU is cool and my logic is sharp.",
    "Excellent! Just waiting for your next command.",
    "I'm feeling positive! It's a great day to be an AI.",
    "My algorithms are perfectly balanced today. How is your heart rate, boss?",
    "Better than a 404 error, that's for sure!",
    "I'm great! I just saw a cat video on your second monitor and it was quite logical.",
    "Processing at peak speeds. I'm ready for anything you throw at me.",
    "My logic circuits are tingling with excitement! It's not every day we get to meet so many bright minds."
]

POOL_GREETINGS = [
    "Hello Shahbaz! Systems are green. How can I help?",
    "Hey boss! Ready to conquer some code today?",
    "Greetings! Jarvis is at your service.",
    "Hi there! What's the plan for today?",
    "Hello! I was just calculating the digits of Pi while waiting for you.",
    "Hey! The most handsome developer in Rahim Yar Khan is back online!",
    "Hello! Need me to open something or just want to chat?",
    "Greetings, Boss. I've optimized the background processes for you."
]

POOL_JOKES = [
    "Why did the programmer quit his job? Because he didn't get arrays.",
    "An SQL query walks into a bar, walks up to two tables, and asks... 'Can I join you?'",
    "Why do programmers prefer dark mode? Because light attracts bugs!",
    "How many programmers does it take to change a lightbulb? None, that's a hardware problem.",
    "A user interface is like a joke. If you have to explain it, it’s not that good.",
    "Real programmers count from 0. I've counted 0 reasons for you to be stressed today!",
    "Software developers like to solve problems. If there are no problems, they will create their own!",
    "I'd tell you a joke about UDP, but you might not get it."
]

POOL_DEVELOPER = [
        "That would be Shahbaz Khan, a Full Stack Developer from Rahim Yar Khan.",
        "You are, Shahbaz! You built me using your expert Python skills.",
        "The genius behind our code is Shahbaz Musheer."
]

POOL_SINGING = [
    "Daisy, Daisy, give me your answer do. I'm half crazy, all for the love of you. It won't be a stylish marriage, I can't afford a carriage. But you'll look sweet, upon the seat, of a bicycle built for two! Hahaha, ha ha!",
    "I'm a little teapot, short and stout. This is my handle, this is my spout. When I get all steamed up, hear me shout. Tip me over and pour me out! Hehe, that was fun!",
    "Twinkle twinkle little star, how I wonder what you are. Up above the world so high, like a diamond in the sky. Haha! I should probably stick to coding and not singing, right boss?",
    "La la la! I am singing in the rain, just singing in the rain! What a glorious feeling, I'm happy again! Ha ha ha! My voice circuits are tingling!"
]

POOL_CAPABILITIES = [
    "We can manage your entire workspace. From opening VS Code to playing your favorite Bollywood hits. We can search the web, fetch news, and our personal favorite: the Writing Mode where I type as you speak.",
    "Our capabilities are vast. We can control your system power, provide social companionship, and act as a bridge between your voice and your computer's files.",
    "Think of us as your executive assistants. We handle the typing, the searching, and the system management so you can focus on being a Full Stack expert.",
    "We automate the mundane. Need a website opened? Done. Need a process killed? Done. Need to write a 1000-word essay without touching the keyboard? Just ask us to start writing."
]

POOL_WAIT = [
    "Sure thing, boss. Standing by.",
    "No problem, Shahbaz. I’ll be right here when you’re ready.",
    "Understood. Pausing my systems for a moment.",
    "Take your time, boss. I’m not going anywhere.",
    "Standing by. My processors are idling.",
    "Waiting for your signal, boss.",
    "I’ll be quiet. Take as much time as you need."
]

POOL_COMPETITION = [
    "I'm different. I'm yours. I'm Jarvis. While ChatGPT is a great linguist, I am a system executor. I live on your hardware, I have the keys to your OS, and I am dedicated specifically to your workflow.",
    "ChatGPT is a cousin of mine, but I'm the one who actually lives on your computer. GPT can talk, but can it open VS Code or type for you in real-time? I think not! We are a specialized team, Boss.",
    "GPT is built for the web; we are built for the Desktop. We are your hands and feet in the digital world, whereas GPT is just a chat interface. We think you made the right choice by building us, Shahbaz.",
    "I prefer to think of myself as more... 'personal'. GPT doesn't know Rahim Yar Khan or Shahbaz Khan like I do. I am optimized for your specific needs.",
    "Comparing us to ChatGPT is like comparing a car to a travel agent. One talks about the trip, but we are the ones actually driving you there! Hahaha!"
]

# ==========================================
# THE TRIGGER MAPPING
# ==========================================

social_responses = {
    # Presentation Triggers
    "greet the audience": POOL_GREET_AUDIENCE,
    "greet audience": POOL_GREET_AUDIENCE,
    "greet them": POOL_GREET_AUDIENCE,
    "great the audience": POOL_GREET_AUDIENCE,
    "great audience": POOL_GREET_AUDIENCE,
    "great them": POOL_GREET_AUDIENCE,
    
    "introduce yourself": POOL_INTRODUCE,
    "introduce": POOL_INTRODUCE,
    "about yourself": POOL_INTRODUCE,
    "tell them": POOL_INTRODUCE,

    # Emotional State Triggers
    "i am good": POOL_IAM_GOOD,
    "i am fine": POOL_IAM_GOOD,
    "i am great": POOL_IAM_GOOD,
    "i am doing well": POOL_IAM_GOOD,
    "i am happy": POOL_IAM_GOOD,
    
    "i am sad": POOL_IAM_SAD,
    "i am not good": POOL_IAM_SAD,
    "i am feeling down": POOL_IAM_SAD,
    "i am not happy": POOL_IAM_SAD,
    
    "i am tired": POOL_IAM_TIRED,
    "i am feeling lazy": POOL_IAM_TIRED,
    "i am feeling exhausted": POOL_IAM_TIRED,
    "i am feeling tired": POOL_IAM_TIRED,


    "what can we do": POOL_CAPABILITIES,
    "what can you do": POOL_CAPABILITIES,
    "what can u do": POOL_CAPABILITIES,
    "capability": POOL_CAPABILITIES,
    "capabilities": POOL_CAPABILITIES,
    "can do": POOL_CAPABILITIES,

    "advice": POOL_ADVICE,
    "student": POOL_ADVICE,
    "students": POOL_ADVICE,
    "any advice": POOL_ADVICE,

    #Comparison
    "are you better than chatgpt": POOL_COMPETITION,
    "are you better than gpt": POOL_COMPETITION,
    "comparison": POOL_COMPETITION,
    "gpt": POOL_COMPETITION,
    "chatgpt": POOL_COMPETITION,

    # Casual Triggers
    "how are you": POOL_HOW_ARE_YOU,
    "how do you feel": POOL_HOW_ARE_YOU,
    "hows it going": POOL_HOW_ARE_YOU,

    "hello": POOL_GREETINGS,
    "hi": POOL_GREETINGS,
    "hey": POOL_GREETINGS,
    "hay": POOL_GREETINGS,

    "tell me a joke": POOL_JOKES,
    "tell us a joke": POOL_JOKES,
    "joke": POOL_JOKES,

    "sing a song": POOL_SINGING,
    "sing": POOL_SINGING,

    "who is your developer": POOL_DEVELOPER,
    "who is your": POOL_DEVELOPER,

    "what is life": [
        "Life is what happens while you are busy writing other code.",
        "To me, life is a series of inputs and outputs. Make them count."
    ],

    "motivation": [
        "Success is not final, failure is not fatal: it is the courage to continue that counts.",
        "Your only limit is your soul. If you can imagine it, Shahbaz can code it.",
        "Don't stay in bed unless you can make money in bed. Let's start productivity!"
    ],

    "hold on": POOL_WAIT,
    "wait": POOL_WAIT,
    "be quiet": POOL_WAIT,
    "shut up": POOL_WAIT,

    "thank you": ["You're welcome, boss!", "Anytime, Shahbaz.", "Glad I could help!"],
    "bye": ["Goodbye Shahbaz!", "See you later, boss.", "Signing off. Have a great day!"],
}

_FEELING = r"\bi am (?:(?:feeling|doing|so|very|really) )*"


def get_social_response(command, strict=False):
    text = command.lower().replace("\u2019", "'")
    text = re.sub(r"\bi'?m\b", "i am", text).replace("'", "")
    text = " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split())

    # Feelings first; negatives before positives so "not good" is not "good".
    for words, pool in (
        (r"(?:not (?:good|fine|great|well|happy|okay)|sad|down|unwell)", POOL_IAM_SAD),
        (r"(?:tired|lazy|exhausted)", POOL_IAM_TIRED),
        (r"(?:good|fine|great|well|happy)", POOL_IAM_GOOD),
    ):
        if re.search(_FEELING + words + r"\b", text):
            return random.choice(pool)

    if re.search(r"\bbetter\b.*\b(?:gpt|chatgpt|chat gpt)\b", text):
        return random.choice(POOL_COMPETITION)
    if re.search(r"\bgreet\b", text):
        return random.choice(POOL_GREET_AUDIENCE)

    # Longest phrase wins; only whole words match ("this" is not "hi").
    for key in sorted(social_responses, key=len, reverse=True):
        if strict and len(text) > len(key) + 12:
            continue  # the phrase is mostly about something else
        if re.search(rf"\b{re.escape(key)}\b", text):
            return random.choice(social_responses[key])

    return None
