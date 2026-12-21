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
Be concrete and specific to the idea: extract a short subject and object/topic phrase and build hooks and script lines around them; never paste the user's whole sentence into a hook. In the avatar cue sheet, add one line on what the creator needs to bring (avatar model or character image, preferred voice, optional prop photo). Never ask clarifying questions; make the best call and deliver the pack."""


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


_STOP = set("the a an and or of to in on for with my your this that from into about over under too very really just then than it its is are was were be been at by as".split())
_VERB = set("reviews review guards guard makes make tries try loves love hates hate meets meet watches watch eats eat cooks cook wraps wrap tapes tape chases chase helps help teaches teach sings sing dances dance plays play builds build draws draw writes write reads read judges judge rates rate opens open finds find brings bring takes take gives give shows show tells tell asks ask learns learn wants want needs need starts start goes go gets get becomes become".split())
_ADVERB = set("fast quickly slowly happily sadly suddenly finally together apart away back up down out off".split())


def _content(words):
    return [w for w in words if len(w) > 1 and w not in _STOP and w not in _VERB
            and w not in _ADVERB and (not w.endswith("ing") or w in {"morning", "cooking", "evening"})]


def _parse_idea(idea):
    words = re.sub(r"[^a-z0-9 ]", " ", re.sub(r"['’]s\b", "", idea.lower())).split()
    vi = next((i for i, w in enumerate(words) if i > 0 and w in _VERB), -1)
    if vi > 0:
        subject = " ".join(_content(words[:vi])[:2])
        object_ = " ".join(_content(words[vi + 1:])[-2:])
        if not object_ and words[-1] != words[vi]:
            object_ = words[-1]
    elif "with" in words:
        wi = words.index("with")
        object_ = " ".join(_content(words[:wi])[-2:])
        subject = " ".join(_content(words[wi + 1:])[:2])
    else:
        c = _content(words)
        subject = " ".join(c[:2])
        object_ = " ".join(c[-2:]) if len(c) >= 4 else (c[2] if len(c) > 2 else "")
    if not subject or subject in {"i", "me", "we", "you"}:
        subject = "companion"
    if not object_ or object_ == subject:
        object_ = "big moment"
    return subject, object_


def fallback_pack(text: str) -> str:
    """Deterministic production pack. Guarantees a useful answer even if the
    LLM endpoint is unavailable during judging."""
    idea = _clean_idea(text)
    s, o = _parse_idea(idea)
    return f"""🎬 Santa's Companion Studio — production pack
Idea: {idea}

1) Hooks (pick one, say it in the first 3 seconds)
   1. "I asked the {s} about the {o}. It filed a formal complaint."
   2. "Rating the {o} until the {s} stages an intervention."
   3. "Nobody warned me the {s} had a whole personality."

2) Timed voiceover script (30–45s, vertical 9:16)
   [0–3s]  Hook: "I asked the {s} about the {o}. It filed a formal complaint."
   [3–15s] Setup: "Meet the {s}. Today is all about the {o} — here is the small moment that made it worth filming."
   [15–35s] Payoff: "Show it in three beats: the {s} notices the {o}, the plan wobbles, then the payoff lands. Fastest cut first, final reaction held."
   [35–45s] Close: "Follow for day 2 — team {s} or team {o}?"

3) Avatar cue sheet (Live2D companion)
   [0–3s]  Surprised eyes + head tilt toward camera as the {o} appears.
   [3–15s] Thinking nod, eyes glance toward the {o}, small smile.
   [15–35s] Happy bounce on each beat; point at the {o} and on-screen text.
   [35–45s] Warm smile + wave; hold 1s for the end card.
   You bring: your avatar model or a clear character image, your preferred voice, and (optional) a photo of the {o}. This pack gives you the words and cues; record or generate the final clip in your usual video tool.

4) Caption (ready to paste)
   The {s} meets the {o} — in 40 seconds 🎄 Day 2 tomorrow?
   #ShortVideo #CreatorTips #AIAvatar #BuildInPublic #MerryShipmas

5) Posting checklist
   ☐ Cover text: "{s} vs {o}" in the biggest font
   ☐ Pinned comment: "Team {s} or team {o}?"
   ☐ Reply to first 5 comments within 1 hour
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
