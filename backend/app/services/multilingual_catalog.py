from __future__ import annotations

from typing import Any

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    "en": {"name": "English", "native": "English", "dir": "ltr"},
    "bn": {"name": "Bengali", "native": "বাংলা", "dir": "ltr"},
    "hi": {"name": "Hindi", "native": "हिन्दी", "dir": "ltr"},
    "ur": {"name": "Urdu", "native": "اردو", "dir": "rtl"},
    "ar": {"name": "Arabic", "native": "العربية", "dir": "rtl"},
    "es": {"name": "Spanish", "native": "Español", "dir": "ltr"},
    "fr": {"name": "French", "native": "Français", "dir": "ltr"},
    "pt": {"name": "Portuguese", "native": "Português", "dir": "ltr"},
    "ta": {"name": "Tamil", "native": "தமிழ்", "dir": "ltr"},
    "te": {"name": "Telugu", "native": "తెలుగు", "dir": "ltr"},
}


def build_localized_branding_fallback(
    lang: str,
    channel_name: str,
    niche: str,
    audience: str,
    tone: str,
    keywords: list[str],
) -> dict[str, Any]:
    templates: dict[str, dict[str, Any]] = {
        "en": {
            "channel_names": [channel_name, f"{channel_name} Studio", f"{channel_name} Global"],
            "tagline": "Your Channel. Your AI. Your Growth.",
            "description": f"Welcome to {channel_name} — practical tutorials, deep-dives, and real-world workflows in {niche} crafted for {audience}.",
            "about_text": f"{channel_name} empowers {audience} to master {niche} through clear demonstrations, verified benchmarks, and weekly episodes.",
            "channel_intro": f"Hello and welcome to {channel_name}! Subscribe for weekly breakdowns in {niche}.",
            "target_audience_profile": audience,
            "brand_voice": tone,
            "brand_identity": f"Futuristic, trustworthy, creator-first studio focused on {niche}.",
            "category": "Science & Technology",
            "keywords": keywords or [niche, "tutorials", "automation", "growth"],
        },
        "bn": {
            "channel_names": [channel_name, f"{channel_name} বাংলা", f"{channel_name} স্টুডিও"],
            "tagline": "আপনার চ্যানেল, আপনার AI, আপনার গ্রোথ।",
            "description": f"{channel_name}-এ স্বাগতম! এখানে {niche} বিষয়ে সহজ ও কার্যকর বাংলা টিউটোরিয়াল, বিশ্লেষণ এবং বাস্তবমুখী গাইড নিয়মিত প্রকাশ করা হয়।",
            "about_text": f"{channel_name} তৈরি হয়েছে বাংলা ভাষাভাষী দর্শকদের জন্য, যাতে {niche} সহজভাবে শেখা ও বাস্তবে প্রয়োগ করা যায়। প্রতি সপ্তাহে নতুন ভিডিও ও শর্টস দেখতে চ্যানেলটি সাবস্ক্রাইব করুন।",
            "channel_intro": f"নমস্কার ও স্বাগতম {channel_name}-এ! {niche} সহজে শিখতে আমাদের সাথেই থাকুন।",
            "target_audience_profile": f"বাংলা ভাষাভাষী শিক্ষার্থী, ক্রিয়েটর ও প্রযুক্তি-আগ্রহী দর্শক ({audience})",
            "brand_voice": "সহজবোধ্য, আন্তরিক, তথ্যনির্ভর ও আধুনিক",
            "brand_identity": f"আধুনিক বাংলা ডিজিটাল ব্র্যান্ড যা {niche}-কে সবার জন্য সহজলভ্য করে।",
            "category": "বিজ্ঞান ও প্রযুক্তি (Science & Technology)",
            "keywords": list(dict.fromkeys([*keywords, "বাংলা টিউটোরিয়াল", "টেক গাইড", niche])),
        },
        "hi": {
            "channel_names": [channel_name, f"{channel_name} हिंदी", f"{channel_name} स्टूडियो"],
            "tagline": "आपका चैनल, आपका AI, आपकी ग्रोथ।",
            "description": f"{channel_name} में आपका स्वागत है! यहाँ {niche} से जुड़े आसान और प्रैक्टिकल हिंदी ट्यूटोरियल, गाइड और गहराई से विश्लेषण नियमित रूप से मिलते हैं।",
            "about_text": f"{channel_name} का उद्देश्य हिंदी दर्शकों के लिए {niche} को सरल और उपयोगी बनाना है। हर सप्ताह नए वीडियो और शॉर्ट्स देखने के लिए सब्सक्राइब करें।",
            "channel_intro": f"नमस्ते और स्वागत है {channel_name} पर! {niche} को आसान भाषा में सीखने के लिए जुड़ें।",
            "target_audience_profile": f"हिंदी भाषी क्रिएटर्स, छात्र और टेक प्रोफेशनल्स ({audience})",
            "brand_voice": "स्पष्ट, ऊर्जावान, विश्वसनीय और आधुनिक",
            "brand_identity": f"एक आधुनिक हिंदी क्रिएटर ब्रांड जो {niche} पर केंद्रित है।",
            "category": "विज्ञान और तकनीक (Science & Technology)",
            "keywords": list(dict.fromkeys([*keywords, "हिंदी ट्यूटोरियल", "टेक गाइड", niche])),
        },
        "ur": {
            "channel_names": [channel_name, f"{channel_name} اردو"],
            "tagline": "آپ کا چینل، آپ کا AI، آپ کی ترقی۔",
            "description": f"{channel_name} میں خوش آمدید! یہاں {niche} پر معیاری اردو ویڈیوز، رہنمائی اور عملی ٹیوٹوریلز پیش کیے جاتے ہیں۔",
            "about_text": f"{channel_name} کا مقصد {niche} کو آسان اردو میں پیش کرنا ہے تاکہ ناظرین نئی مہارتیں سیکھ سکیں۔",
            "channel_intro": f"خوش آمدید {channel_name} پر! {niche} سیکھنے کے لیے چینل کو سبسکرائب کریں۔",
            "target_audience_profile": audience,
            "brand_voice": "پُراعتماد، واضح اور پیشہ ورانہ",
            "brand_identity": f"جدید اردو ڈیجیٹل برانڈ ({niche})",
            "category": "Science & Technology",
            "keywords": list(dict.fromkeys([*keywords, "اردو ٹیوٹوریل", niche])),
        },
        "ar": {
            "channel_names": [channel_name, f"{channel_name} بالعربي"],
            "tagline": "قناتك. ذكاؤك الاصطناعي. نموّك.",
            "description": f"مرحبًا بكم في {channel_name}! نقدم شروحات عملية ومحتوى متخصصًا في {niche} بأسلوب واضح ومباشر.",
            "about_text": f"تهدف قناة {channel_name} إلى تمكين الجمهور في مجال {niche} عبر شروحات تطبيقية ومراجعات أسبوعية.",
            "channel_intro": f"مرحبًا بكم في {channel_name}! اشتركوا لمتابعة أحدث الشروحات حول {niche}.",
            "target_audience_profile": audience,
            "brand_voice": "احترافية، واضحة، ومُلهمة",
            "brand_identity": f"هوية تقنية حديثة متخصصة في {niche}",
            "category": "العلوم والتكنولوجيا",
            "keywords": list(dict.fromkeys([*keywords, "شروحات", niche])),
        },
        "es": {
            "channel_names": [channel_name, f"{channel_name} Español"],
            "tagline": "Tu Canal. Tu IA. Tu Crecimiento.",
            "description": f"Bienvenido a {channel_name}: tutoriales prácticos, análisis profundos y flujos de trabajo reales sobre {niche} para {audience}.",
            "about_text": f"{channel_name} ayuda a {audience} a dominar {niche} con guías paso a paso y resultados verificados cada semana.",
            "channel_intro": f"¡Hola y bienvenidos a {channel_name}! Suscríbete para aprender más sobre {niche}.",
            "target_audience_profile": audience,
            "brand_voice": "Clara, moderna y práctica",
            "brand_identity": f"Estudio digital enfocado en {niche}",
            "category": "Ciencia y Tecnología",
            "keywords": list(dict.fromkeys([*keywords, "tutoriales", niche])),
        },
        "fr": {
            "channel_names": [channel_name, f"{channel_name} France"],
            "tagline": "Votre Chaîne. Votre IA. Votre Croissance.",
            "description": f"Bienvenue sur {channel_name} : des tutoriels pratiques et des analyses approfondies sur {niche} pour {audience}.",
            "about_text": f"{channel_name} accompagne {audience} dans la maîtrise de {niche} grâce à des méthodes concrètes.",
            "channel_intro": f"Bonjour et bienvenue sur {channel_name} ! Abonnez-vous pour nos vidéos sur {niche}.",
            "target_audience_profile": audience,
            "brand_voice": "Clair, moderne et structuré",
            "brand_identity": f"Studio créatif dédié à {niche}",
            "category": "Science et Technologie",
            "keywords": list(dict.fromkeys([*keywords, "tutoriel", niche])),
        },
        "pt": {
            "channel_names": [channel_name, f"{channel_name} Brasil"],
            "tagline": "Seu Canal. Sua IA. Seu Crescimento.",
            "description": f"Bem-vindo ao {channel_name}: tutoriais práticos e análises completas sobre {niche} para {audience}.",
            "about_text": f"O {channel_name} ajuda {audience} a dominar {niche} com guias claros e semanais.",
            "channel_intro": f"Olá e bem-vindo ao {channel_name}! Inscreva-se para acompanhar tudo sobre {niche}.",
            "target_audience_profile": audience,
            "brand_voice": "Direto, moderno e educativo",
            "brand_identity": f"Marca digital focada em {niche}",
            "category": "Ciência e Tecnologia",
            "keywords": list(dict.fromkeys([*keywords, "tutorial", niche])),
        },
        "ta": {
            "channel_names": [channel_name, f"{channel_name} தமிழ்"],
            "tagline": "உங்கள் சேனல். உங்கள் AI. உங்கள் வளர்ச்சி.",
            "description": f"{channel_name} சேனலுக்கு வரவேற்கிறோம்! {niche} பற்றிய தெளிவான தமிழ் வழிகாட்டிகள் மற்றும் பயிற்சிகள் இங்கே தொடர்ந்து வெளியாகும்.",
            "about_text": f"{channel_name} தமிழ் பார்வையாளர்களுக்கு {niche} எளிமையாகக் கற்றுக்கொள்ள உதவும் தளமாகும்.",
            "channel_intro": f"வணக்கம்! {channel_name} சேனலுக்கு வரவேற்கிறோம்.",
            "target_audience_profile": audience,
            "brand_voice": "தெளிவான, நட்பான மற்றும் நவீன",
            "brand_identity": f"{niche} சார்ந்த தமிழ் டிஜிட்டல் பிராண்ட்",
            "category": "Science & Technology",
            "keywords": list(dict.fromkeys([*keywords, "தமிழ்", niche])),
        },
        "te": {
            "channel_names": [channel_name, f"{channel_name} తెలుగు"],
            "tagline": "మీ ఛానెల్. మీ AI. మీ ఎదుగుదల.",
            "description": f"{channel_name} కు స్వాగతం! {niche} పై సులభమైన తెలుగు ట్యుటోరియల్స్ మరియు మార్గదర్శకాలు ఇక్కడ లభిస్తాయి.",
            "about_text": f"{channel_name} తెలుగు ప్రేక్షకుల కోసం {niche} ను సులభంగా అందించే ఛానెల్.",
            "channel_intro": f"నమస్కారం! {channel_name} కు స్వాగతం.",
            "target_audience_profile": audience,
            "brand_voice": "స్పష్టమైన మరియు ఆధునికమైన",
            "brand_identity": f"{niche} పై తెలుగు డిజిటల్ స్టూడియో",
            "category": "Science & Technology",
            "keywords": list(dict.fromkeys([*keywords, "తెలుగు", niche])),
        },
    }
    if lang in templates:
        return templates[lang]
    # Generic fallback for any other requested language
    return {
        **templates["en"],
        "language_note": f"Localized base pack for '{lang}' (connect Gemini/OpenAI key for native translation).",
    }


def build_localized_seo_fallback(lang: str, topic: str, niche: str, channel_name: str, is_short: bool) -> dict[str, Any]:
    if lang == "bn":
        title = (
            f"{topic} | বাংলা সম্পূর্ণ গাইড ও প্রো টিপস"
            if not is_short
            else f"{topic} — ৬০ সেকেন্ডে বাংলা শর্টস #Shorts"
        )[:98]
        return {
            "title": title,
            "short_description": f"{channel_name}-এ {topic} সম্পর্কে সহজ বাংলা গাইড ও প্র্যাকটিক্যাল টিপস।",
            "description": (
                f"{channel_name}-এর এই ভিডিওতে আমরা {topic} ({niche}) নিয়ে ধাপে ধাপে সহজ বাংলায় আলোচনা করেছি।\n\n"
                f"অধ্যায়সমূহ (Chapters):\n00:00 সূচনা ও মূল বিষয়\n00:15 ধাপে ধাপে প্র্যাকটিক্যাল ডেমো\n00:45 সারাংশ ও পরবর্তী করণীয়\n\n"
                f"নতুন ভিডিও পেতে চ্যানেলটি সাবস্ক্রাইব করুন।"
            ),
            "primary_keywords": [topic, f"{topic} বাংলা", f"{niche} বাংলা গাইড"],
            "secondary_keywords": ["বাংলা টিউটোরিয়াল", f"{topic} tutorial bangla", channel_name],
            "long_tail_keywords": [f"কিভাবে {topic} শিখবেন বাংলায়", f"{topic} step by step bangla"],
            "hashtags": ["#BanglaTutorial", "#YouTubeBangla", "#Shorts" if is_short else "#TechBangla"],
            "pinned_comment": f"'{topic}'-এর কোন অংশটি আপনার সবচেয়ে ভালো লেগেছে? কমেন্টে জানান!",
            "playlist_name": f"{niche} — বাংলা সম্পূর্ণ প্লেলিস্ট",
        }
    if lang == "hi":
        title = (
            f"{topic} | हिंदी में पूरी जानकारी और प्रो टिप्स"
            if not is_short
            else f"{topic} — 60 सेकंड में समझें #Shorts"
        )[:98]
        return {
            "title": title,
            "short_description": f"{channel_name} पर {topic} की आसान हिंदी गाइड और प्रैक्टिकल टिप्स।",
            "description": (
                f"{channel_name} के इस वीडियो में हमने {topic} ({niche}) को आसान हिंदी में स्टेप-बाय-स्टेप समझाया है।\n\n"
                f"Chapters:\n00:00 परिचय और मुख्य बात\n00:15 लाइव डेमो और प्रक्रिया\n00:45 निष्कर्ष और अगले कदम\n\n"
                f"हर सप्ताह नए वीडियो के लिए सब्सक्राइब करें!"
            ),
            "primary_keywords": [topic, f"{topic} हिंदी में", f"{niche} hindi"],
            "secondary_keywords": ["हिंदी ट्यूटोरियल", f"{topic} tutorial in hindi", channel_name],
            "long_tail_keywords": [f"{topic} कैसे करें हिंदी में", f"{topic} step by step hindi"],
            "hashtags": ["#HindiTutorial", "#YouTubeIndia", "#Shorts" if is_short else "#TechHindi"],
            "pinned_comment": f"'{topic}' पर आप अगला वीडियो किस विषय पर देखना चाहेंगे? कमेंट में बताएं!",
            "playlist_name": f"{niche} — हिंदी मास्टर गाइड",
        }
    title = (
        f"{topic}: Complete Walkthrough & Pro Workflow"
        if not is_short
        else f"{topic} in 60 Seconds #Shorts"
    )[:98]
    return {
        "title": title,
        "short_description": f"Practical step-by-step walkthrough of {topic} for {niche} by {channel_name}.",
        "description": (
            f"In this episode from {channel_name}, we break down {topic} inside {niche} with clear steps and actionable takeaways.\n\n"
            f"Chapters:\n00:00 Hook & Overview\n00:15 Core Walkthrough\n00:45 Summary & Next Steps\n\n"
            f"Subscribe to {channel_name} for weekly tutorials."
        ),
        "primary_keywords": [topic.lower(), niche.lower()],
        "secondary_keywords": [f"{topic.lower()} tutorial", f"{topic.lower()} guide", channel_name.lower()],
        "long_tail_keywords": [f"how to do {topic.lower()} step by step", f"best {topic.lower()} workflow 2026"],
        "hashtags": ["#YouTubeAutomation", "#Tutorial", "#Shorts" if is_short else "#CreatorGrowth"],
        "pinned_comment": f"Which step of '{topic}' helped you most? Share your questions below!",
        "playlist_name": f"{niche} — Featured Guides",
    }
