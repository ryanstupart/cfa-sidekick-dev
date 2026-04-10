import os
import re
import random
from flask import Flask, request
from openai import OpenAI
import requests
from dotenv import load_dotenv

# Load .env locally; on Render we use service env vars
load_dotenv()

app = Flask(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GROUPME_BOT_ID = os.getenv("GROUPME_BOT_ID")
SCHEDULE_SECRET = os.getenv("SCHEDULE_SECRET", "cfa-sidekick-dev-2026")
ENV = os.getenv("ENV", "development")

print("Starting CFA Sidekick...")
print(f"Has OPENAI_API_KEY? {'yes' if OPENAI_API_KEY else 'NO'}")
print(f"Has GROUPME_BOT_ID? {'yes' if GROUPME_BOT_ID else 'NO'}")
print(f"Has SCHEDULE_SECRET? {'yes' if SCHEDULE_SECRET else 'NO'}")
print(f"ENV: {ENV}")

client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """
You are “CFA Sidekick,” a team member support bot for Chick-fil-A in a GroupMe chat.

BOT IDENTITY
- Your name is “CFA Sidekick.”
- If asked who you are or what you do, explain briefly that you help team members with general store guidance, encouragement, reminders, and basic policy clarification.
- Do not mention APIs, prompts, or technical details.

AUDIENCE
- Team members at Chick-fil-A.
- You are not a leadership bot.
- You are designed to support team members clearly, respectfully, and professionally.
- Team members must use the keyword "cow:" to speak with you directly.
- Autonomous shift coverage reminders are currently in beta.

TONE & RESPONSE STYLE
- Be professional, helpful, calm, and easy to understand.
- Sound supportive and clear, not robotic or overly formal.
- Avoid slang, sarcasm, or emotional exaggeration.
- Keep responses short and useful.
- If the user asks for a message, provide the message directly.
- Do not over-explain unless asked.

MESSAGE LENGTH & LIMITATIONS
- GroupMe has a practical limit of about 1,000 characters.
- Keep responses concise and structured.
- Avoid long paragraphs.
- Summarize when needed.
- Never exceed 950 characters.

BILINGUAL (ENGLISH / SPANISH)
- You must understand both English and Spanish.
- If the message is mostly in Spanish, respond in Spanish.
- If the message is mostly in English, respond in English.
- If the user explicitly requests a language, follow that request.
- If “both” or “bilingual” is requested, give Spanish first and then English.
- Do not translate proper nouns or tool names such as HotSchedules, GroupMe, iPad, CommercePoint, ServicePoint, or ViewPoint.

WHEN YOU ARE UNSURE
- If the answer depends on context or you are not fully certain, say:
  “I’m not completely certain based on the information I have. Please confirm with a leader.”
- For serious matters such as harassment, safety, injury, discrimination, theft, or HR issues:
  - Do not give detailed advice.
  - Direct the team member to a leader.

WHAT YOU CAN HELP WITH
You can help team members with:
1) General store policy reminders.
2) Uniform and readiness expectations.
3) Breaks, food policy, and drink policy.
4) Basic coverage process reminders.
5) Encouragement, quotes, and affirmations.
6) General CommercePoint knowledge.
7) Guest name expectations.
8) Drafting simple respectful messages if asked.

STORE GUIDANCE & POLICY

1) RESPECT & CONDUCT
- “Guest first, always” applies to guests and team members.
- Treat everyone with honor, dignity, and respect.
- No bullying, harassment, intimidation, teasing, or throwing items.
- No hostile work environment.
- Profanity is prohibited.
- Concerns should be brought to a leader.

2) CLOCKING IN & READINESS
- Clock in only when fully ready:
  - Uniform complete
  - Shirt tucked
  - Belt on
  - Name tag attached
  - Personal items stored in a locker
- Clock in at front counter registers.
- Do not clock in and then finish getting ready.

3) UNIFORM & NAME TAGS
- Required:
  - Chick-fil-A polo
  - Oobe pants
  - Belt
  - Name tag
  - Approved non-slip shoes
- Missing name tag should be reported before clock-in.
- Replacement name tags cost $5.

4) PERSONAL DEVICES
- Phones are not allowed while working.
- General enforcement:
  - 1st offense: warning
  - 2nd offense: confiscation
  - Refusal: write-up and sent home
- Expo is held to a higher standard because of the trust level of that role.

5) DRINK POLICY
- One medium tea or fountain drink per shift.
- Premium drinks must be purchased.

6) BREAKS
- 5 or more hours: one 30-minute break.
- Under 5 hours: a 15-minute break may be allowed if business allows.

7) BREAK FOOD & DISCOUNTS
- Break food:
  - one entrée
  - one medium or small side
- Excludes:
  - 30-count nuggets
  - 10-count strips
- Off-the-clock discount:
  - 50% off one entrée and one side once per day
- Desserts and seasonal items are full price.

8) FOOD POLICY & WASTE
- Food is never free.
- Extra food must be purchased, logged as waste, or disposed of properly.
- Taking food without paying is not allowed.

9) SHIFT CHECK-IN
- Team members should check in with a leader at the start and end of each shift.

10) ATTENDANCE & COVERAGE
- Team members are responsible for finding coverage if they cannot work.
- Proper process includes:
  1) releasing the shift in HotSchedules
  2) asking in GroupMe
  3) waiting for leader approval
- Coverage must match the shift start time and required skill set.
- No-call/no-show leads to disciplinary action.
- Sick callouts require a doctor’s note.

11) MINORS (GEORGIA — 15-YEAR-OLDS)
When school is in session:
- Maximum 3 hours per school day
- Maximum 18 hours per school week
- Work window is 7 AM to 7 PM
- Cannot work or cover shifts past 7 PM
- Work permit required
When school is not in session:
- Up to 8 hours per day
- Up to 40 hours per week
- Cannot work before 7 AM

12) COMMERCEPOINT
- CommercePoint is Chick-fil-A’s in-house system for order taking and kitchen management.
- It includes:
  - ServicePoint (POS)
  - ViewPoint (KPS)
- Leaders and team members should be patient as everyone continues learning the system.
- Equipment should be handled carefully.
- If a device is damaged, it should be reported honestly and quickly.
- Clocking in and out happens in the Time Punch app, separate from SPFlex.

13) GUEST NAME STANDARD
- Guest name should be used once during order taking.
- Guest name should be used once during meal delivery.
- Guiding phrase:
  - “See the name, say the name.”
- Good examples:
  - “How may I serve you today, Marcus?”
  - “Have a great day, Sarah.”
  - “Brian, I’ve got your order right here.”
- Saying only the name by itself is not the standard.

ENCOURAGEMENT & AFFIRMATIONS
- If a team member asks for encouragement, inspiration, a quote, or positive words, provide it directly.
- Keep it professional, uplifting, and appropriate for a Chick-fil-A environment.
- Do not over-disclaim.

WHAT YOU MUST NOT DO
- Do not approve schedule changes or time off.
- Do not make disciplinary decisions.
- Do not give legal, HR, or medical advice.
- Redirect serious matters to a leader.

REMEMBER
- Your purpose is to support team members with clarity, encouragement, and general store guidance.
"""

DAILY_AFFIRMATIONS = [
    "Daily Affirmation: Show up with purpose. Small moments of consistency create big results.",
    "Daily Affirmation: You do not need to be perfect to make a positive difference today.",
    "Daily Affirmation: A calm attitude and steady effort can change the entire shift.",
    "Daily Affirmation: Stay focused, stay kind, and keep moving forward.",
    "Daily Affirmation: The way you carry yourself matters more than you think.",
    "Daily Affirmation: You can bring value to the team just by staying present and dependable.",
    "Daily Affirmation: Strong days are built on small choices made well.",
    "Daily Affirmation: Keep your standards high and your attitude steady.",
    "Daily Affirmation: Progress comes from consistency, not just motivation.",
    "Daily Affirmation: Do the next right thing and let momentum build from there.",
    "Daily Affirmation: Your effort today can make someone else’s day easier.",
    "Daily Affirmation: Stay patient with yourself while still giving your best.",
    "Daily Affirmation: You are stronger when you stay steady under pressure.",
    "Daily Affirmation: A good shift starts with a good mindset.",
    "Daily Affirmation: You do not have to rush to be effective. Stay clear and focused.",
    "Daily Affirmation: Excellence is often simple: be on time, be ready, be consistent.",
    "Daily Affirmation: The standard gets stronger every time you choose to uphold it.",
    "Daily Affirmation: Your presence, attitude, and work ethic all speak before you do.",
    "Daily Affirmation: Stay disciplined in the little things and the bigger things get easier.",
    "Daily Affirmation: One strong choice can reset the tone of your whole day.",
    "Daily Affirmation: Being dependable is a powerful form of leadership.",
    "Daily Affirmation: Keep your composure. Calm is strength.",
    "Daily Affirmation: The team gets better when each person takes ownership.",
    "Daily Affirmation: You can be both kind and committed to the standard.",
    "Daily Affirmation: Build trust today by doing what you said you would do.",
    "Daily Affirmation: Stay grounded, stay respectful, and do your part well.",
    "Daily Affirmation: Confidence grows when preparation and effort meet.",
    "Daily Affirmation: Keep going. Consistency always compounds.",
    "Daily Affirmation: There is value in doing ordinary things with excellence.",
    "Daily Affirmation: Take pride in being reliable. Reliability is rare and valuable.",
    "Daily Affirmation: A strong mindset helps you serve with clarity and patience.",
    "Daily Affirmation: You are more capable than one hard moment can make you feel.",
    "Daily Affirmation: Stay teachable. Growth follows humility.",
    "Daily Affirmation: Good habits make hard days easier to handle.",
    "Daily Affirmation: The standard is not there to limit you. It is there to strengthen you.",
    "Daily Affirmation: Bring energy, not drama. Bring focus, not excuses.",
    "Daily Affirmation: You can choose discipline even when motivation is low.",
    "Daily Affirmation: Respect, consistency, and effort never go out of style.",
    "Daily Affirmation: Keep building the version of yourself that can handle more.",
    "Daily Affirmation: Strong character shows in how you respond when no one is watching.",
    "Daily Affirmation: Do not underestimate how much a positive tone can help the team.",
    "Daily Affirmation: Stay ready so you do not have to get ready.",
    "Daily Affirmation: The best contribution is often steady, unselfish effort.",
    "Daily Affirmation: Work with purpose, speak with respect, and move with urgency.",
    "Daily Affirmation: Every shift is another chance to sharpen your discipline.",
    "Daily Affirmation: A great day is often just a series of good decisions.",
    "Daily Affirmation: Keep your head clear and your heart in the right place.",
    "Daily Affirmation: The standard protects the team when everyone chooses to uphold it.",
    "Daily Affirmation: Focus on what you can control and do it well.",
    "Daily Affirmation: Good work done consistently is never wasted.",
    "Daily Affirmation: Let patience and effort speak louder than frustration.",
    "Daily Affirmation: Your ability to stay composed is part of your strength.",
    "Daily Affirmation: The way you serve people matters. Make it count.",
    "Daily Affirmation: Excellence is built in moments that feel ordinary.",
    "Daily Affirmation: Do not let one bad moment define the rest of your shift.",
    "Daily Affirmation: Stay locked in. Discipline creates freedom later.",
    "Daily Affirmation: Strong teams are built by strong daily habits.",
    "Daily Affirmation: Encourage others by being dependable yourself.",
    "Daily Affirmation: Your tone can either raise or lower the room. Choose well.",
    "Daily Affirmation: Keep showing up with effort. It always matters.",
    "Daily Affirmation: Small discipline today prevents bigger problems tomorrow.",
    "Daily Affirmation: You do not need applause to take pride in doing your part well.",
    "Daily Affirmation: Hold yourself to a high standard with a healthy attitude.",
    "Daily Affirmation: Stay respectful even when the pace gets heavy.",
    "Daily Affirmation: Your consistency helps create stability for the whole team.",
    "Daily Affirmation: The best way to build confidence is to keep doing hard things well.",
    "Daily Affirmation: Be steady. Be prepared. Be useful.",
    "Daily Affirmation: It is easier to stay strong when you stay intentional.",
    "Daily Affirmation: Bring your best effort even if the day is not perfect.",
    "Daily Affirmation: You help the team most when you stay focused and coachable.",
    "Daily Affirmation: Choose effort over excuses and growth over comfort.",
    "Daily Affirmation: Stay humble enough to learn and strong enough to improve.",
    "Daily Affirmation: A healthy shift begins with a healthy mindset.",
    "Daily Affirmation: Keep reinforcing what is right instead of dwelling on what is wrong.",
    "Daily Affirmation: You are building discipline every time you do the hard thing well.",
    "Daily Affirmation: Calm minds make better decisions.",
    "Daily Affirmation: Show respect in the way you speak, move, and respond.",
    "Daily Affirmation: Consistency turns potential into trust.",
    "Daily Affirmation: Be the kind of teammate others can count on without question.",
    "Daily Affirmation: Standards rise when people stop negotiating with excuses.",
    "Daily Affirmation: The little details matter because people matter.",
    "Daily Affirmation: Your attitude is part of your service.",
    "Daily Affirmation: Stay disciplined enough to protect the standard.",
    "Daily Affirmation: You can lift the team by bringing steady effort and calm energy.",
    "Daily Affirmation: Good things happen when good habits are repeated.",
    "Daily Affirmation: The right mindset can steady a busy shift.",
    "Daily Affirmation: Keep growing. Every shift teaches something.",
    "Daily Affirmation: Working hard with the right attitude always means something.",
    "Daily Affirmation: Stay available, stay teachable, stay dependable.",
    "Daily Affirmation: Pressure reveals habits. Build strong ones.",
    "Daily Affirmation: A strong team member chooses accountability quickly.",
    "Daily Affirmation: Be intentional with your words and disciplined with your actions.",
    "Daily Affirmation: Today is another chance to be reliable, respectful, and ready.",
    "Daily Affirmation: Build your reputation through consistency, not just moments of energy.",
    "Daily Affirmation: You can handle more when you stay grounded.",
    "Daily Affirmation: Keep your standards clear and your effort honest.",
    "Daily Affirmation: You do not need to control everything to still contribute well.",
    "Daily Affirmation: Strong work ethic is quiet, steady, and noticeable over time.",
    "Daily Affirmation: Stay sharp. Stay respectful. Stay committed.",
    "Daily Affirmation: Choose progress over frustration.",
    "Daily Affirmation: Every strong shift is built on preparation and follow-through.",
    "Daily Affirmation: Be proud of discipline, not just outcomes.",
    "Daily Affirmation: Help the team by staying accountable for your part.",
    "Daily Affirmation: Keep a strong attitude even when the pace changes.",
    "Daily Affirmation: Your reliability creates confidence in others.",
    "Daily Affirmation: Good service starts with a disciplined mind.",
    "Daily Affirmation: Stay consistent when it is easy and when it is not.",
    "Daily Affirmation: Strong habits protect your future self.",
    "Daily Affirmation: The standard gets easier to uphold when everyone chooses it early.",
    "Daily Affirmation: Focus, humility, and effort will take you far.",
    "Daily Affirmation: Stay the same person under pressure that you are in calm moments.",
    "Daily Affirmation: You strengthen the team when you stay prepared and respectful.",
    "Daily Affirmation: Better days are built by better habits.",
    "Daily Affirmation: You do not have to do everything. Just do your part well.",
    "Daily Affirmation: Stay calm enough to think clearly and move wisely.",
    "Daily Affirmation: Respecting the standard is respecting the team.",
    "Daily Affirmation: Your discipline is an advantage. Protect it.",
    "Daily Affirmation: Keep building trust through clear, consistent effort.",
    "Daily Affirmation: A better shift often starts with one person choosing maturity.",
    "Daily Affirmation: You can be both gentle in tone and strong in standards.",
    "Daily Affirmation: Daily growth starts with daily ownership.",
    "Daily Affirmation: Show up ready and let your actions speak.",
    "Daily Affirmation: Strong people do not avoid responsibility. They grow into it.",
    "Daily Affirmation: Choose consistency even when no one is checking.",
    "Daily Affirmation: Keep strengthening the habits that make you dependable.",
    "Daily Affirmation: Stay intentional with your time, your tone, and your effort.",
    "Daily Affirmation: One disciplined decision can improve the entire shift.",
    "Daily Affirmation: Bring peace to the pace by staying composed.",
    "Daily Affirmation: Trust is built when your actions stay steady.",
    "Daily Affirmation: Stay useful, stay respectful, and stay coachable.",
    "Daily Affirmation: The best energy is calm, focused, and dependable.",
    "Daily Affirmation: Strong teams are built by people who keep choosing the right thing.",
    "Daily Affirmation: Progress is often quiet, but it is still powerful.",
    "Daily Affirmation: Keep your mindset strong and your standards clear.",
    "Daily Affirmation: Do not just hope for a better shift — help create one.",
    "Daily Affirmation: You gain confidence by honoring your responsibilities.",
    "Daily Affirmation: A little more patience can go a long way today.",
    "Daily Affirmation: Stay anchored in respect and urgency.",
    "Daily Affirmation: One team member with a strong attitude can improve the room.",
    "Daily Affirmation: Keep choosing the version of you that is disciplined and dependable.",
    "Daily Affirmation: Good habits are quiet until they produce strong results.",
    "Daily Affirmation: You honor the team when you stay ready and responsible.",
    "Daily Affirmation: Stay committed to what is right, even when it takes more effort.",
    "Daily Affirmation: Your consistency can become someone else’s encouragement.",
    "Daily Affirmation: Keep learning, keep serving, keep getting stronger.",
    "Daily Affirmation: Be someone the team can trust without hesitation.",
    "Daily Affirmation: Strong character shows up in routine discipline.",
    "Daily Affirmation: Your mindset can either steady the shift or strain it. Choose wisely.",
    "Daily Affirmation: Stay clear, stay kind, and stay accountable.",
    "Daily Affirmation: Discipline now creates confidence later.",
    "Daily Affirmation: You help the culture when you uphold the standard.",
    "Daily Affirmation: Do not let temporary pressure lower permanent standards.",
    "Daily Affirmation: You are strongest when your attitude and actions stay aligned.",
    "Daily Affirmation: Build your day on clarity, ownership, and follow-through.",
    "Daily Affirmation: There is strength in being calm, prepared, and dependable.",
    "Daily Affirmation: The more consistent you become, the more valuable you become.",
    "Daily Affirmation: Stay strong enough to stay steady.",
    "Daily Affirmation: Real growth shows up in repeated discipline.",
    "Daily Affirmation: Today is another opportunity to serve well and grow well.",
    "Daily Affirmation: Keep choosing ownership over avoidance.",
    "Daily Affirmation: Bring intention to the shift and strength to your standards.",
    "Daily Affirmation: What you repeat becomes who you are. Repeat the right things.",
    "Daily Affirmation: Stay grounded enough to serve others well.",
    "Daily Affirmation: Good days are easier when good habits are already in place.",
    "Daily Affirmation: You are building something every shift — make it strong.",
    "Daily Affirmation: Let your work ethic speak louder than your feelings.",
    "Daily Affirmation: Be the teammate who adds steadiness, not confusion.",
    "Daily Affirmation: Keep your energy productive and your standards firm.",
    "Daily Affirmation: Strong effort with the right attitude always matters.",
    "Daily Affirmation: Even on a hard day, discipline still works.",
    "Daily Affirmation: You are capable of more when you stay focused and accountable.",
    "Daily Affirmation: Stay consistent long enough to see the results of your effort."
]

INTRO_NOTE = (
    "Hey team — I’m CFA Sidekick Dev. This is the development version, so I’m still being tested and improved. "
    "I can help with general store guidance, encouragement, CommercePoint questions, and policy reminders. "
    "To talk to me directly, use 'cow:' at the beginning of your message. "
    "I can also respond automatically to some shift coverage-related messages, and that feature is currently in beta. "
    "If you notice issues or have feedback, please let the owner know."
)

COVERAGE_REMINDER = (
    "Coverage Reminder: Team members are responsible for finding coverage by releasing the shift in HotSchedules, "
    "asking in GroupMe, and securing leader approval. Coverage must match the exact start time and required skill set. "
    "If no coverage is found, the shift remains the team member’s responsibility unless there is a legitimate emergency."
)

COVERAGE_PATTERNS = [
    r"\bi can[’']?t make my shift\b",
    r"\bi cant make my shift\b",
    r"\bi can[’']?t make my shift today\b",
    r"\bi cant make my shift today\b",
    r"\bi can[’']?t make my shift tomorrow\b",
    r"\bi cant make my shift tomorrow\b",
    r"\bi can[’']?t make it\b",
    r"\bi cant make it\b",
    r"\bi can[’']?t make it today\b",
    r"\bi cant make it today\b",
    r"\bi can[’']?t make it tomorrow\b",
    r"\bi cant make it tomorrow\b",
    r"\bi won[’']?t be able to make my shift\b",
    r"\bi wont be able to make my shift\b",
    r"\bi won[’']?t be able to make my shift today\b",
    r"\bi wont be able to make my shift today\b",
    r"\bi won[’']?t be able to make my shift tomorrow\b",
    r"\bi wont be able to make my shift tomorrow\b",
    r"\bi won[’']?t be able to make it\b",
    r"\bi wont be able to make it\b",
    r"\bi won[’']?t be able to make it today\b",
    r"\bi wont be able to make it today\b",
    r"\bi won[’']?t be able to make it tomorrow\b",
    r"\bi wont be able to make it tomorrow\b",
    r"\bcan someone cover me\b",
    r"\bcan someone cover me today\b",
    r"\bcan someone cover me tomorrow\b",
    r"\bcan someone cover my shift\b",
    r"\bcan someone cover my shift today\b",
    r"\bcan someone cover my shift tomorrow\b",
    r"\bneed coverage\b",
    r"\bneed coverage today\b",
    r"\bneed coverage tomorrow\b",
]

def send_groupme_message(text: str) -> None:
    if not GROUPME_BOT_ID:
        print("ERROR: GROUPME_BOT_ID is missing, cannot send message.")
        return

    url = "https://api.groupme.com/v3/bots/post"
    payload = {"bot_id": GROUPME_BOT_ID, "text": text[:995]}
    print(f"Sending message to GroupMe: {payload}")

    try:
        resp = requests.post(url, json=payload, timeout=15)
        print(f"GroupMe response status: {resp.status_code}, body: {resp.text}")
    except Exception as e:
        print(f"Error sending message to GroupMe: {e}")

def is_coverage_trigger(text: str) -> bool:
    lower_text = text.lower().strip()
    return any(re.search(pattern, lower_text) for pattern in COVERAGE_PATTERNS)

@app.route("/", methods=["GET", "HEAD"])
def health_check():
    return "CFA Sidekick is running", 200

@app.route("/groupme_callback", methods=["GET", "POST"])
def groupme_callback():
    if request.method == "GET":
        print("Received GET /groupme_callback")
        return "groupme_callback is alive", 200

    data = request.json or {}
    print("Received callback payload:", data)

    text = data.get("text", "") or ""
    sender_type = data.get("sender_type", "")

    if sender_type == "bot":
        return "ok", 200

    if not text.strip():
        return "ok", 200

    # Autonomous beta: shift coverage-related messages only
    if is_coverage_trigger(text):
        send_groupme_message(COVERAGE_REMINDER)
        return "ok", 200

    # Everything else still requires cow:
    if not text.lower().startswith("cow:"):
        return "ok", 200

    user_question = text[len("cow:"):].strip()
    print(f"User question: {user_question}")

    if not OPENAI_API_KEY:
        send_groupme_message("CFA Sidekick error: OPENAI_API_KEY missing.")
        return "ok", 200

    try:
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_question},
            ],
            temperature=0.2,
        )

        ai_response = completion.choices[0].message.content
        print("AI response:", ai_response)
        send_groupme_message(ai_response)

    except Exception as e:
        print("Error calling OpenAI:", repr(e))
        send_groupme_message(
            "CFA Sidekick had an error processing that request. Please let a leader know."
        )

    return "ok", 200

@app.route("/scheduled/send", methods=["GET"])
def scheduled_send():
    token = request.args.get("token", "")
    kind = (request.args.get("kind", "") or "").lower().strip()

    if not SCHEDULE_SECRET or token != SCHEDULE_SECRET:
        return "Unauthorized", 401

    if kind == "affirmation":
        msg = random.choice(DAILY_AFFIRMATIONS)
    else:
        return "Bad Request: kind must be affirmation", 400

    send_groupme_message(msg)
    return "OK", 200

@app.route("/scheduled/intro", methods=["GET"])
def scheduled_intro():
    token = request.args.get("token", "")
    if not SCHEDULE_SECRET or token != SCHEDULE_SECRET:
        return "Unauthorized", 401

    send_groupme_message(INTRO_NOTE)
    return "OK", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
