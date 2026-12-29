# Vega Mark 9: Privacy Notice

_Version 2026-12-28_

## The short version

- Vega runs **on your own computer**. There is **no Vega account, no Vega server, no analytics and no telemetry**. The people who wrote Vega receive **no data** from you and cannot see your chats, keys, projects or files.
- Everything Vega stores is kept in **your browser's storage** and in a **`data` folder next to the program**. You can export or erase all of it from Settings at any time.
- When you chat, your message is sent **directly from your browser to the AI provider you chose** (Google Gemini, Groq or Anthropic) using **your own API key**. That provider's privacy policy then applies to that data.
- Some features contact public web services when you use them (weather, maps, image search, and so on). They are listed below. Those services can see your IP address and the request you make, as with any website.

## 1. Who is responsible for your data

Vega is free, open-source software that you run yourself. The authors do not collect, receive, host or process your personal data, so they are not a "controller" or "processor" of it. **You** control the copy of Vega on your computer and the data in it. If you share your computer, your `data` folder or your browser profile with someone, they can see what Vega has stored.

If someone else hosts Vega for you (for example a company or a school), that host is responsible for what it collects. This notice only describes the software as published.

## 2. What Vega stores on your computer

| What | Where | Notes |
|---|---|---|
| Settings (name, how to address you, language, voice, provider, effects) | Browser `localStorage` and `data/vega_state.json` | Name is optional. |
| **API keys** (AI provider, optional YouTube) | **Browser `localStorage` only** | Never written to `data/`, never included in exports, never sent anywhere except the provider they belong to. |
| Conversation history | Browser `localStorage` and `data/vega_state.json` | Optional: untick "Remember my conversation" and nothing is kept after you close the tab. |
| Projects (plans, notes, ideas, parts, mind maps, pinned images) | Browser `localStorage` and `data/` | |
| CAD models, exports and project files | `data/projects/<project>/` | Only inside this folder. |
| Your consent record | Browser `localStorage` | Stores the version of these documents you accepted. |

The launcher listens on `127.0.0.1` only, so other devices on your network cannot reach it. It refuses requests that come from other websites. It does not write request URLs, search queries or message contents to any log.

**Keys in browser storage:** anything with access to your browser profile or a malicious browser extension could read them. Use a key with a spending limit, and revoke it if you think it was exposed.

## 3. What leaves your computer, and when

Nothing is sent until you use a feature. The table lists every outside service Vega can call.

| Service | Used for | What it can receive | When |
|---|---|---|---|
| Google Gemini (`generativelanguage.googleapis.com`) | AI chat, optional image generation | Your messages and context you add (project text, your name if set, a city name if location is on), plus your API key | If you pick Gemini |
| Groq (`api.groq.com`) | AI chat | As above | If you pick Groq |
| Anthropic (`api.anthropic.com`) | AI chat | As above | If you pick Anthropic |
| Open-Meteo | Weather and geocoding | Coordinates or place name you ask about | Weather views |
| RainViewer, ArcGIS tiles, OpenStreetMap Nominatim | Map tiles, radar, place search | Map area and place names | Map views |
| NASA EONET, USGS | Natural-event and earthquake data | A standard data request | Those views |
| adsbdb | Flight route lookup | Aircraft or flight identifiers | Flight view |
| OSIRIS (`osirisai.live`) | Public camera listings | Your search area | Camera view. Third-party service, terms unknown. |
| Openverse, Wikimedia Commons, Flickr | Image search | Your search words | Image search |
| Pollinations (`image.pollinations.ai`) | Default image generation | **Your image prompt** | If you generate an image |
| CoinGecko | Crypto prices | Coin names | If you ask for prices |
| YouTube and Spotify embeds | Playing music | Standard embed requests; those companies may set their own cookies | When you play music |
| Leaflet and hls.js from cdnjs (`cdnjs.cloudflare.com`) | Map and video libraries | Your IP address and browser details | When a map or video opens |
| **Unofficial sources** (DuckDuckGo pages; Piped/Invidious servers) | Web search, extra image results, YouTube search | Your search words | **Only if you turn on "Allow unofficial sources" (off by default)** |

Your IP address is visible to every service you contact. If this matters to you, use a VPN.

**Location.** Off by default. If you turn it on, your browser asks for permission and Vega keeps a rough position for "near me" features. Only a **city-level name** is included in AI prompts, never coordinates. Map and weather services receive the coordinates needed to answer.

**Microphone and speech.** Voice input uses your browser's speech recognition. Depending on your browser (for example Chrome), audio may be processed by the browser vendor's speech service. Vega itself does not record or store audio. Speech output uses your device's voices.

**Cameras.** Only view cameras and streams that you own or are allowed to access. Camera credentials you enter are your responsibility.

## 4. Your choices and rights

- **Export:** Settings > EXPORT MY DATA downloads your settings, conversation and projects as JSON (API keys are excluded).
- **Erase:** Settings > ERASE ALL MY DATA deletes browser storage and the `data` folder. You can also delete the `data` folder and clear the site data in your browser by hand.
- **Stop sharing:** untick location and unofficial sources, or close Vega.
- Because the authors hold none of your data, requests to access, correct or delete it are answered by the tools above. Requests about data held by an AI provider or another service must go to that service.

## 5. Children

Vega is not directed at children under 13 (or the higher age required where you live), and AI providers set their own age limits. Do not use Vega if you are below the age your AI provider allows.

## 6. Security

We try to make safe choices (local-only binding, request origin checks, SSRF protection, folder-scoped file access), but no software is perfectly secure. See `SECURITY.md` to report a vulnerability.

## 7. Changes

If this notice changes in a way that matters, the version date at the top changes and Vega asks for your acceptance again.

## 8. Contact

Open an issue on the project's repository for questions about this notice. Do not post personal data or API keys in public issues.
