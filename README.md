# Kindle Highlights → Instagram

Turn your Kindle highlights into shareable Instagram content — with one-click translation to Spanish.

## What it does

1. **Import** — Upload your `My Clippings.txt` from your Kindle device
2. **Browse** — Browse all highlights by book, search full text
3. **Select** — Pick the highlights you want to turn into a post
4. **Generate** — Claude writes an Instagram caption + hashtags in the tone you choose
5. **Translate** — Switch to a Spanish version (caption + hashtags) with one click
6. **Preview** — See a styled quote card you can screenshot for your post

## Quick start

```bash
# 1. Enter the project
cd project1_knowledge_to_content

# 2. Add your Anthropic API key
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 3. Run
./run.sh
```

Open **http://localhost:8000** in your browser.

## Getting your Kindle clippings

Connect your Kindle via USB. The file lives at:

```
Kindle/documents/My Clippings.txt
```

Copy it to your computer, then upload it in the app header.

## Stack

| Layer | Technology |
|-------|------------|
| Backend | Python · FastAPI · SQLite |
| AI | Anthropic Claude (`claude-opus-4-6`) |
| Frontend | Vanilla HTML / CSS / JS (no build step) |

## Content tones

| Tone | Description |
|------|-------------|
| Inspirational | Warm, motivating, uplifting |
| Educational | Clear, informative, insight-driven |
| Conversational | Casual, relatable, friend-to-friend |
| Provocative | Bold, challenging assumptions |

## Card styles for Instagram

Four card styles to screenshot: **Gradient**, **Dark**, **Light**, **Minimal**.

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Your Anthropic API key from console.anthropic.com |
