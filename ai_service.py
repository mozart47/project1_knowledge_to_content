"""
AI service — Claude-powered content generation and translation.
"""

import os
from typing import List, Optional

import anthropic


def _client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. "
            "Create a .env file with ANTHROPIC_API_KEY=your_key and restart the server."
        )
    return anthropic.Anthropic(api_key=api_key)


TONE_DESCRIPTIONS = {
    "inspirational": "warm, motivating, and uplifting — encourage the reader to take action or reflect",
    "educational": "clear, informative, and insightful — explain why this idea matters",
    "conversational": "casual, relatable, and direct — talk to the reader like a friend",
    "provocative": "bold, thought-provoking — challenge assumptions and spark debate",
}


def generate_instagram_content(
    highlights: List[dict],
    tone: str = "inspirational",
) -> dict:
    """
    Generate an Instagram caption + hashtags from a list of highlights.
    Returns {"caption": str, "hashtags": str}.
    """
    tone_desc = TONE_DESCRIPTIONS.get(tone, TONE_DESCRIPTIONS["inspirational"])

    highlights_block = "\n\n".join(
        f'From "{h["book_title"]}" by {h["author"]}:\n"{h["text"]}"'
        for h in highlights
    )

    prompt = f"""You are a social media content creator who helps readers share book insights on Instagram.

Here are book highlights the user has selected:

{highlights_block}

Create an engaging Instagram post with a {tone_desc} tone.

Requirements:
- Caption: 3–5 short paragraphs. Weave the ideas into a cohesive, personal reflection — do NOT just restate the quotes. Start with a compelling opening hook.
- End the caption with a question to invite engagement (e.g. "What do you think?").
- Hashtags: 15–20 relevant hashtags covering the book topic, reading, self-improvement, and the specific subject matter.

Format your response EXACTLY like this (nothing before CAPTION:):

CAPTION:
[caption here]

HASHTAGS:
[hashtags here]"""

    message = _client().messages.create(
        model="claude-opus-4-6",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )

    text = message.content[0].text.strip()

    caption = ""
    hashtags = ""

    if "CAPTION:" in text and "HASHTAGS:" in text:
        parts = text.split("HASHTAGS:", 1)
        caption = parts[0].replace("CAPTION:", "", 1).strip()
        hashtags = parts[1].strip()
    else:
        caption = text
        hashtags = "#books #reading #knowledge #quotes #bookstagram #selfimprovement"

    return {"caption": caption, "hashtags": hashtags}


def translate_to_spanish(caption: str, hashtags: str) -> dict:
    """
    Translate the caption and regenerate hashtags in Spanish.
    Returns {"caption": str, "hashtags": str}.
    """
    prompt = f"""Translate the following Instagram caption to Spanish.

Guidelines:
- Make it feel natural and engaging in Spanish — not a word-for-word translation.
- Keep the same tone, structure, and paragraph breaks.
- After the translated caption, regenerate 15–20 hashtags in Spanish (relevant to the topic).

Format your response EXACTLY like this:

CAPTION:
[translated caption]

HASHTAGS:
[Spanish hashtags]

Original caption to translate:
{caption}

Original hashtags (for topic reference only, regenerate them in Spanish):
{hashtags}"""

    message = _client().messages.create(
        model="claude-opus-4-6",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )

    text = message.content[0].text.strip()

    translated_caption = ""
    translated_hashtags = ""

    if "CAPTION:" in text and "HASHTAGS:" in text:
        parts = text.split("HASHTAGS:", 1)
        translated_caption = parts[0].replace("CAPTION:", "", 1).strip()
        translated_hashtags = parts[1].strip()
    else:
        translated_caption = text
        translated_hashtags = "#libros #lectura #conocimiento #citas #librostagram"

    return {"caption": translated_caption, "hashtags": translated_hashtags}
