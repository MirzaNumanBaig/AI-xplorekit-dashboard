"""Static configuration for the AI-xplorekit collector: sources, topics, watchlists."""

# ---- RSS / Atom / JSON news sources -------------------------------------------------
# ai_only=True  -> feed is already AI-focused, keep everything
# ai_only=False -> general tech feed, keep only items that look AI-related
# NOTE: DeepMind, Meta AI, Stability, 36Kr and Jiqizhixin serve bot-block pages to automated clients; removed on purpose.
FEEDS = [
    # --- AI news (USA / global) ---
    dict(lang="en", id="techcrunch-ai", name="TechCrunch AI", url="https://techcrunch.com/category/artificial-intelligence/feed/", region="US", group="news", ai_only=True),
    dict(lang="en", id="verge-ai", name="The Verge AI", url="https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", region="US", group="news", ai_only=True),
    dict(lang="en", id="venturebeat-ai", name="VentureBeat AI", url="https://venturebeat.com/category/ai/feed/", region="US", group="news", ai_only=True),
    dict(lang="en", id="mit-tr-ai", name="MIT Technology Review", url="https://www.technologyreview.com/topic/artificial-intelligence/feed", region="US", group="news", ai_only=True),
    dict(lang="en", id="wired-ai", name="WIRED AI", url="https://www.wired.com/feed/tag/ai/latest/rss", region="US", group="news", ai_only=True),
    dict(lang="en", id="ars", name="Ars Technica", url="https://feeds.arstechnica.com/arstechnica/technology-lab", region="US", group="news", ai_only=False),
    dict(lang="en", id="decoder", name="The Decoder", url="https://the-decoder.com/feed/", region="EU", group="news", ai_only=True),
    dict(lang="en", id="marktechpost", name="MarkTechPost", url="https://www.marktechpost.com/feed/", region="US", group="news", ai_only=True),
    dict(lang="en", id="ainews", name="AI News", url="https://www.artificialintelligence-news.com/feed/", region="US", group="news", ai_only=True),
    # --- Newsletters / analysts ---
    dict(lang="en", id="importai", name="Import AI", url="https://importai.substack.com/feed", region="US", group="insight", ai_only=True),
    dict(lang="en", id="latent", name="Latent Space", url="https://www.latent.space/feed", region="US", group="insight", ai_only=True),
    dict(lang="en", id="simonw", name="Simon Willison", url="https://simonwillison.net/atom/everything/", region="US", group="insight", ai_only=False),
    dict(lang="en", id="lastweekinai", name="Last Week in AI", url="https://lastweekin.ai/feed", region="US", group="insight", ai_only=True),
    dict(lang="en", id="bensbites", name="Ben's Bites", url="https://www.bensbites.com/feed", region="US", group="insight", ai_only=True),
    # --- Labs & vendors ---
    dict(lang="en", id="openai", name="OpenAI", url="https://openai.com/news/rss.xml", region="US", group="lab", ai_only=True),
    dict(lang="en", id="google-ai", name="Google AI Blog", url="https://blog.google/technology/ai/rss/", region="US", group="lab", ai_only=True),
    dict(lang="en", id="hf-blog", name="Hugging Face Blog", url="https://huggingface.co/blog/feed.xml", region="US", group="lab", ai_only=True),
    dict(lang="en", id="nvidia-blog", name="NVIDIA Blog", url="https://blogs.nvidia.com/feed/", region="US", group="lab", ai_only=False),
    dict(lang="en", id="nvidia-dev", name="NVIDIA Developer", url="https://developer.nvidia.com/blog/feed", region="US", group="lab", ai_only=False),
    dict(lang="en", id="aws-ml", name="AWS Machine Learning", url="https://aws.amazon.com/blogs/machine-learning/feed/", region="US", group="lab", ai_only=True),
    dict(lang="en", id="mistral", name="Mistral AI", url="https://mistral.ai/rss.xml", region="EU", group="lab", ai_only=True),
    dict(lang="en", id="elevenlabs", name="ElevenLabs", url="https://elevenlabs.io/blog/rss.xml", region="US", group="lab", ai_only=True),
    # --- China ---
    dict(lang="en", id="synced", name="Synced Review", url="https://syncedreview.com/feed/", region="CN", group="china", ai_only=True),
    dict(lang="zh", id="qbitai", name="量子位 QbitAI", url="https://www.qbitai.com/feed", region="CN", group="china", ai_only=True),
    dict(lang="en", id="scmp-tech", name="SCMP Tech", url="https://www.scmp.com/rss/36/feed", region="CN", group="china", ai_only=False),
    dict(lang="en", id="scmp-china-tech", name="SCMP China Tech", url="https://www.scmp.com/rss/320663/feed", region="CN", group="china", ai_only=False),
    dict(lang="zh", id="ithome", name="IT之家", url="https://www.ithome.com/rss/", region="CN", group="china", ai_only=False),
    dict(lang="zh", id="sspai", name="少数派", url="https://sspai.com/feed", region="CN", group="china", ai_only=False),
    # --- Mobile / consumer ---
    dict(lang="en", id="androidauthority", name="Android Authority", url="https://www.androidauthority.com/feed/", region="US", group="mobile", ai_only=False),
    dict(lang="en", id="9to5google", name="9to5Google", url="https://9to5google.com/feed/", region="US", group="mobile", ai_only=False),
    dict(lang="en", id="9to5mac", name="9to5Mac", url="https://9to5mac.com/feed/", region="US", group="mobile", ai_only=False),
    dict(lang="en", id="gsmarena", name="GSMArena", url="https://www.gsmarena.com/rss-news-reviews.php3", region="EU", group="mobile", ai_only=False),
    # --- Business / funding / monetization ---
    dict(lang="en", id="sifted", name="Sifted", url="https://sifted.eu/feed", region="EU", group="business", ai_only=False),
    dict(lang="en", id="producthunt", name="Product Hunt AI", url="https://www.producthunt.com/feed?category=artificial-intelligence", region="US", group="launch", ai_only=True),
    # --- Research ---
    dict(lang="en", id="arxiv-ai", name="arXiv cs.AI", url="http://export.arxiv.org/rss/cs.AI", region="US", group="research", ai_only=True, max_items=25),
    # --- Non-English sources (the blog writer translates & rewrites these into English) ---
    dict(lang="zh", id="ifanr", name="爱范儿 ifanr", url="https://www.ifanr.com/feed", region="CN", group="china", ai_only=False),
    dict(lang="zh", id="leiphone", name="雷峰网 Leiphone", url="https://www.leiphone.com/feed", region="CN", group="china", ai_only=False),
    dict(lang="zh", id="geekpark", name="极客公园 GeekPark", url="https://www.geekpark.net/rss", region="CN", group="china", ai_only=False),
    dict(lang="de", id="heise-de", name="heise online", url="https://www.heise.de/rss/heise-atom.xml", region="EU", group="news", ai_only=False),
    dict(lang="de", id="t3n-de", name="t3n", url="https://t3n.de/rss.xml", region="EU", group="news", ai_only=False),
    dict(lang="de", id="golem-de", name="Golem.de", url="https://rss.golem.de/rss.php?feed=RSS2.0", region="EU", group="news", ai_only=False),
    dict(lang="fr", id="numerama-fr", name="Numerama", url="https://www.numerama.com/feed/", region="EU", group="news", ai_only=False),
    dict(lang="fr", id="siecle-fr", name="Siècle Digital", url="https://siecledigital.fr/feed/", region="EU", group="news", ai_only=False),
    dict(lang="ja", id="itmedia-ai-jp", name="ITmedia AI+", url="https://rss.itmedia.co.jp/rss/2.0/aiplus.xml", region="JP", group="news", ai_only=True),
    dict(lang="ja", id="gigazine-jp", name="GIGAZINE", url="https://gigazine.net/news/rss_2.0/", region="JP", group="news", ai_only=False),
    dict(lang="ko", id="aitimes-kr", name="AI Times Korea", url="https://www.aitimes.com/rss/allArticle.xml", region="KR", group="news", ai_only=True),
    dict(lang="ru", id="habr-ru", name="Habr AI", url="https://habr.com/ru/rss/hubs/artificial_intelligence/articles/?fl=ru", region="RU", group="news", ai_only=True),
    dict(lang="pt", id="tecmundo-br", name="TecMundo", url="https://rss.tecmundo.com.br/feed", region="BR", group="news", ai_only=False),
]

# ---- Topic classifier (regex, case-insensitive) --------------------------------------
TOPICS = {
    "video":        ("Video generation", r"video[- ]gen|text[- ]to[- ]video|image[- ]to[- ]video|\bsora\b|\bveo\b|kling|runway|hailuo|seedance|\bwan ?2|hunyuan ?video|\bltx\b|\bpika\b|luma ai|ai video|视频生成"),
    "image":        ("Image generation", r"image[- ]gen|text[- ]to[- ]image|diffusion|\bflux\b|midjourney|stable diffusion|dall[- ]?e|imagen|ideogram|nano banana|gpt-image|seedream|comfyui|图像生成|文生图"),
    "audio":        ("Audio / voice / music", r"text[- ]to[- ]speech|\btts\b|voice clon|speech|elevenlabs|suno|\budio\b|music gen|\baudio\b|whisper|voice agent|voice ai|语音"),
    "captions":     ("Captions & dubbing", r"caption|subtitle|transcri|dubbing|speech[- ]to[- ]text|\basr\b|字幕"),
    "lipsync":      ("Lip-sync & avatars", r"lip[- ]?sync|talking head|avatar|digital human|heygen|synthesia|deepfake|hedra|数字人"),
    "open":         ("Open / offline models", r"open[- ]source|open[- ]weight|on[- ]device|offline|llama\.cpp|ollama|gguf|quantiz|self[- ]host|local llm|run locally|开源"),
    "closed":       ("Hosted / API models", r"\bapi\b|proprietary|closed[- ]source|gpt-?\d|chatgpt|gemini|claude|grok|\bo\d\b|reasoning model|frontier model"),
    "business":     ("AI & business", r"funding|raises?\b|series [a-e]\b|valuation|\bipo\b|acquir|acquisition|startup|enterprise|layoff|earnings|investor|融资|估值"),
    "monetization": ("Monetization", r"monetiz|pricing|subscription|revenue|\barr\b|advertis|\bads\b|side hustle|make money|paid plan|usage[- ]based|business model|creator economy|profit|商业化"),
    "usa":          ("USA", r"openai|anthropic|\bxai\b|microsoft|\bmeta\b|google|amazon|apple|u\.s\.|\bus\b government|white house|congress|silicon valley|trump|pentagon"),
    "china":        ("China", r"china|chinese|beijing|shanghai|shenzhen|deepseek|qwen|alibaba|baidu|tencent|bytedance|moonshot|kimi|zhipu|\bglm\b|minimax|huawei|sensetime|中国|国产|大模型"),
    "nvidia":       ("NVIDIA & chips", r"nvidia|\bgpu|cuda|blackwell|rubin|\bh100|\bh200|\bb200|\bchips?\b|\btpu|semiconductor|\bamd\b|tsmc|data ?cent(er|re)|英伟达|算力|芯片"),
    "mobile":       ("AI in mobile", r"smartphone|iphone|android|\bpixel\b|galaxy|snapdragon|apple intelligence|gemini nano|siri|\bnpu\b|on-device ai|手机"),
    "agents":       ("Agents & coding", r"\bagents?\b|\bmcp\b|agentic|coding assistant|copilot|cursor|claude code|codex|智能体"),
    "robotics":     ("Robotics", r"robot|humanoid|embodied|机器人"),
    "policy":       ("Policy & safety", r"regulat|\blaws?\b|lawsuit|copyright|ai safety|\bpolicy|\bban(s|ned)?\b|export control|\beu ai act|alignment|监管"),
    "research":     ("Research", r"arxiv|\bpaper\b|benchmark|researchers|state[- ]of[- ]the[- ]art|\bsota\b"),
    "github":       ("GitHub / OSS", r"github|open[- ]source repo|\brepo\b"),
}

AI_RELEVANCE = r"\bKI\b|künstliche intelligenz|intelligence artificielle|\bIA\b|inteligência artificial|人工知能|生成AI|生成ai|인공지능|искусственн|нейросет|\bai\b|a\.i\.|artificial intelligence|\bllms?\b|\bgpt|gemini|claude|openai|anthropic|nvidia|machine learning|generative|diffusion|chatbot|neural|copilot|deepseek|qwen|人工智能|大模型|智能体|算力|英伟达|\bAI\b|模型|生成式"

# ---- GitHub topic searches -----------------------------------------------------------
GITHUB_TOPICS = {
    "Video generation": ["video-generation", "text-to-video", "image-to-video"],
    "Image generation": ["text-to-image", "stable-diffusion", "flux", "image-generation"],
    "Speech & TTS": ["text-to-speech", "tts", "voice-cloning"],
    "Captions & ASR": ["speech-recognition", "whisper", "subtitles"],
    "Lip-sync & avatars": ["lip-sync", "talking-head", "digital-human"],
    "Local / offline LLMs": ["local-llm", "llama-cpp", "ollama", "gguf"],
    "Agents & MCP": ["ai-agents", "mcp", "agentic-ai"],
    "On-device / mobile AI": ["on-device-ai", "mobile-ai", "mlc-llm"],
    "Robotics & embodied": ["embodied-ai", "humanoid-robot"],
}

# Open / offline model repos to track (live stars + last push). Missing repos are skipped.
MODEL_WATCH = [
    ("Video", "Wan-Video/Wan2.1"), ("Video", "Tencent-Hunyuan/HunyuanVideo"), ("Video", "Lightricks/LTX-Video"),
    ("Video", "THUDM/CogVideo"), ("Video", "hpcaitech/Open-Sora"), ("Video", "genmoai/mochi"),
    ("Image", "black-forest-labs/flux"), ("Image", "comfyanonymous/ComfyUI"), ("Image", "huggingface/diffusers"),
    ("Image", "AUTOMATIC1111/stable-diffusion-webui"), ("Image", "Stability-AI/generative-models"), ("Image", "QwenLM/Qwen-Image"),
    ("Audio", "openai/whisper"), ("Audio", "SWivid/F5-TTS"), ("Audio", "resemble-ai/chatterbox"),
    ("Audio", "coqui-ai/TTS"), ("Audio", "facebookresearch/audiocraft"), ("Audio", "fishaudio/fish-speech"),
    ("Captions", "SYSTRAN/faster-whisper"), ("Captions", "m-bain/whisperX"), ("Captions", "ggml-org/whisper.cpp"),
    ("Lip-sync", "OpenTalker/SadTalker"), ("Lip-sync", "bytedance/LatentSync"), ("Lip-sync", "Rudrabha/Wav2Lip"),
    ("Lip-sync", "TMElyralab/MuseTalk"), ("Lip-sync", "KwaiVGI/LivePortrait"),
    ("LLM runtime", "ggml-org/llama.cpp"), ("LLM runtime", "ollama/ollama"), ("LLM runtime", "vllm-project/vllm"),
    ("LLM runtime", "lmstudio-ai/lms"), ("LLM runtime", "mlc-ai/mlc-llm"),
    ("LLM", "deepseek-ai/DeepSeek-V3"), ("LLM", "QwenLM/Qwen3"), ("LLM", "meta-llama/llama-models"),
    ("LLM", "openai/gpt-oss"), ("LLM", "moonshotai/Kimi-K2"), ("LLM", "zai-org/GLM-4.5"),
    ("Agents", "langchain-ai/langchain"), ("Agents", "modelcontextprotocol/servers"), ("Agents", "microsoft/autogen"),
    ("Agents", "Panniantong/Agent-Reach"),
]

# Hosted / online products to track by news buzz + Google Trends interest.
HOSTED_WATCH = {
    "Video": ["Sora", "Veo", "Kling", "Runway", "Hailuo", "Seedance", "Pika", "Luma"],
    "Image": ["Midjourney", "Flux", "Ideogram", "Imagen", "Stable Diffusion", "Nano Banana", "Seedream"],
    "Audio": ["ElevenLabs", "Suno", "Udio", "Whisper", "Cartesia"],
    "Lip-sync & avatars": ["HeyGen", "Synthesia", "Hedra", "Sync Labs", "D-ID"],
    "Chat / LLM": ["ChatGPT", "Gemini", "Claude", "DeepSeek", "Grok", "Qwen", "Kimi", "Llama", "Mistral"],
}

# ---- Google Trends -------------------------------------------------------------------
TRENDS_GEOS = {"US": "United States", "GB": "United Kingdom", "IN": "India", "HK": "Hong Kong", "SG": "Singapore"}
TRENDS_GROUPS = {
    "Video models":  ["Sora", "Veo", "Kling AI", "Runway", "AI video generator"],
    "Image models":  ["Midjourney", "Flux AI", "AI image generator", "Stable Diffusion", "Ideogram"],
    "Audio & voice": ["ElevenLabs", "Suno AI", "AI voice generator", "text to speech", "AI music"],
    "Chat & LLM":    ["ChatGPT", "Gemini", "Claude", "DeepSeek", "Grok"],
    "Monetization":  ["make money with AI", "AI side hustle", "AI automation agency", "AI SaaS", "AI influencer"],
    "Local / mobile": ["Ollama", "run LLM locally", "Apple Intelligence", "Galaxy AI", "AI phone"],
}
TRENDS_RELATED_SEED = ["AI", "AI tools", "AI video"]

# ---- YouTube / video queries via Agent Reach ------------------------------------------
YOUTUBE_QUERIES = ["AI video generation new model", "AI news this week", "open source AI model release", "AI tools for creators", "AI monetization business"]
