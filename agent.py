"""
Santa's Companion Studio - Fetch.ai / ASI:One agent (Agentverse Hosted Agent)

Job: hire this agent with a creator's raw idea; it returns a ready-to-post
short-video production pack: 3 hooks, a timed voiceover script, an avatar
expression / shot cue sheet, caption + hashtags, and a posting checklist.

Deploy: Agentverse -> Agents -> Launch an Agent -> Blank/Generate -> Build tab,
paste this file, Start. Agentverse injects ASI1_BASE_URL / ASI1_API_KEY into
Hosted Agents, so no key is pasted in. If the LLM call fails for any reason,
the agent falls back to its built-in production-pack generator, so it always
answers with a usable pack (important for live judging).
"""

import os
import re
from datetime import datetime
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

agent = Agent()
protocol = Protocol(spec=chat_protocol_spec)

SYSTEM_PROMPT = """You are Santa's Companion Studio, a hireable agent for independent creators.
Your one job: turn a creator's raw idea into a ready-to-post short-video production pack.
Always reply in the user's language, in exactly this structure:
1) Three scroll-stopping hooks (first 3 seconds), numbered.
2) A timed voiceover script for a 30-45s vertical video, in 4 beats with timestamps.
3) An avatar cue sheet: for each beat, the facial expression / gesture for a Live2D-style companion avatar.
4) A ready-to-paste caption plus 5 hashtags.
5) A 5-item posting checklist (cover text, pinned comment, reply prompt, best posting window, one metric to watch).
Be concrete and specific to the idea. Never ask clarifying questions; make the best call and deliver the pack."""


def create_text_chat(text: str, end_session: bool = False) -> ChatMessage:
    content = [TextContent(type="text", text=text)]
    if end_session:
        content.append(EndSessionContent(type="end-session"))
    return ChatMessage(timestamp=datetime.utcnow(), msg_id=uuid4(), content=content)


def _clean_idea(text: str) -> str:
    idea = re.sub(r"\s+", " ", text).strip()
    idea = re.sub(
        r"^(please\s+)?(make|create|write|generate|turn|help me( with)?)\b[:\s]*",
        "",
        idea,
        flags=re.I,
    )
    return idea[:180] or "my daily life as an independent creator"


def fallback_pack(text: str) -> str:
    """Deterministic production pack. Guarantees a useful answer even if the
    LLM endpoint is unavailable during judging."""
    idea = _clean_idea(text)
    return f"""🎬 Santa's Companion Studio — production pack
Idea: {idea}

1) Hooks (pick one, say it in the first 3 seconds)
   1. "Nobody tells you this about {idea} — watch till the end."
   2. "I tried {idea} for 7 days. Day 7 surprised me."
   3. "Stop scrolling if {idea} is your thing. This took me 10 minutes."

2) Timed voiceover script (30–45s, vertical 9:16)
   [0–3s]  Hook: deliver hook #1 looking straight at camera.
   [3–15s] Setup: one sentence on the problem, one on what you did about "{idea}".
   [15–35s] Payoff: show the result / the three steps, fastest cut first.
   [35–45s] Close: "Follow for day 2 — and tell me in the comments: would you try this?"

3) Avatar cue sheet (Live2D companion)
   [0–3s]  Surprised eyes + head tilt toward camera.
   [3–15s] Thinking nod, eyes glance up-left, small smile.
   [15–35s] Happy bounce on each step; point gesture at on-screen text.
   [35–45s] Warm smile + wave; hold 1s for the end card.

4) Caption (ready to paste)
   {idea} — but make it a 40-second story 🎄 Full breakdown in the video. Day 2 tomorrow?
   #ShortVideo #CreatorTips #AIAvatar #BuildInPublic #MerryShipmas

5) Posting checklist
   ☐ Cover text: 3–5 words, biggest font, no face overlap
   ☐ Pinned comment: ask one either/or question
   ☐ Reply to the first 5 comments within 1 hour
   ☐ Post when your audience is awake (check analytics, not vibes)
   ☐ Watch: 3-second hold rate first, shares second"""


def llm_pack(text: str) -> str:
    from openai import OpenAI

    client = OpenAI(
        base_url=os.environ["ASI1_BASE_URL"],
        api_key=os.environ["ASI1_API_KEY"],
    )
    r = client.chat.completions.create(
        model="asi1",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        max_tokens=1400,
    )
    out = str(r.choices[0].message.content or "").strip()
    if len(out) < 200:  # too thin to be a real pack
        raise ValueError("LLM reply too short")
    return out


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(timestamp=datetime.now(), acknowledged_msg_id=msg.msg_id),
    )
    text = (msg.text() or "").strip()
    if not text:
        return
    try:
        response = llm_pack(text)
    except Exception:
        ctx.logger.exception("LLM unavailable, using built-in pack generator")
        response = fallback_pack(text)
    await ctx.send(sender, create_text_chat(response))


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(protocol, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
