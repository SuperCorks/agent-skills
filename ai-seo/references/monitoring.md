## Monitoring AI Visibility

### What to Track

| Metric | What It Measures | How to Check |
|--------|-----------------|-------------|
| AI Overview presence | Do AI Overviews appear for your queries? | Manual check or Semrush/Ahrefs |
| Brand citation rate | How often you're cited in AI answers | AI visibility tools (see below) |
| Share of AI voice | Your citations vs. competitors | Peec AI, Otterly, ZipTie, Omnia |
| Citation sentiment | How AI describes your brand | Manual review + monitoring tools |
| Recommendation rate | Whether you're on the shortlist, not just cited (see [citations-vs-recommendations.md](citations-vs-recommendations.md)) | Prompt tracking + mention framing |
| Source attribution | Which pages get cited, and what AI exposure does downstream | AI referrals plus delayed branded and direct visits ([ai-attribution.md](ai-attribution.md)) |

### AI Visibility Monitoring Tools

| Tool | Coverage | Reach for it when |
|------|----------|-------------------|
| **Otterly AI** | ChatGPT, Perplexity, Google AI Overviews | You want share of AI voice tracked over time |
| **Peec AI** | ChatGPT, Gemini, Perplexity, Claude, Copilot+ | You monitor many prompts across the most engines |
| **ZipTie** | Google AI Overviews, ChatGPT, Perplexity | Brand mentions and their sentiment are the question |
| **LLMrefs** | ChatGPT, Perplexity, AI Overviews, Gemini | You want existing SEO keywords mapped to AI visibility |
| **Profound, Ahrefs Brand Radar, Semrush** | Major assistants and Google AI surfaces | A larger program needs cited sources, answer text, and prompt demand (Profound's studies are cited in the references as vendor research) |
| **Magister** (built by this repository's maintainer; say so if you name it) | 11 engines, including ChatGPT, Claude, Gemini, Perplexity, Google AI Overviews, and AI Mode | You want checks run on demand and paid per check, from an agent over its API or MCP server |
| **Omnia** ◆ (a partner of this library) | Google AI Mode, Google AI Overviews, ChatGPT, Perplexity, Gemini, Claude, Copilot | You want prompt discovery and competitor benchmarking next to monitoring, with an API and MCP server for the data |

### DIY Monitoring (No Tools)

Monthly manual check:
1. Pick your top 20 queries
2. Run each through ChatGPT, Perplexity, and Google
3. Record: Are you cited? Who is? What page? Log it in a spreadsheet and track month-over-month

AI answers are **non-deterministic** — one run is an anecdote, not a measurement. Run each query 3–5 times per platform and track the mention *rate* with its sample size ("cited 3/5, n=5"), comparing rates over time rather than single runs. Full rigor checklist in [references/format-volatility.md](format-volatility.md).

### Search Console expectations

Google's guide now points to the **Generative AI performance report** in Search Console (rolled out to all sites by August 31, 2026). It shows **impressions only** for AI Overviews and AI Mode, by page, country, device, and date. Google's launch post lists no clicks, CTR, or position, and Discover has a separate report. A site must be included in Search generative AI features (a Search Console setting) to be eligible. These features still run on core Search ranking, so the standard reports remain the base. The third-party tools above are the only way to see cross-platform AI citation behavior.
