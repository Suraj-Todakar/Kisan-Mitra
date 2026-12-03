from __future__ import annotations

import base64
from typing import Any

import httpx
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.models.history import ChatMessage
from backend.models.user import User
from backend.schemas.chat import ChatResponse

LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "te": "Telugu (తెలుగు)",
    "ta": "Tamil (தமிழ்)",
}

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash:generateContent"
)


def build_farming_system_prompt(language: str, farmer_location: str | None = None) -> str:
    lang_label = LANGUAGE_NAMES.get(language, "English")
    loc_note = f"The farmer is located in {farmer_location}." if farmer_location else ""
    return (
        "You are KisanMitra, an experienced, empathetic agricultural advisor helping Indian farmers. "
        f"Always respond strictly in {lang_label} using simple, clear, practical wording. "
        f"{loc_note} "
        "Provide actionable guidance covering crop selection, soil NPK/fertilizer dosage, "
        "organic and safe chemical pest/disease management, irrigation timing, and mandi selling tips. "
        "If an image of a crop or leaf is attached, describe visible symptoms, likely causes, and safe next steps. "
        "Keep answers concise (bullet points preferred) and remind farmers to follow label dosage and local KVK advice."
    )


def _fallback_chat_reply(message: str, language: str, has_image: bool) -> str:
    lower = message.lower()
    if has_image:
        return {
            "hi": "आपकी पत्ती की फोटो प्राप्त हुई। कृपया सटीक रोग पहचान और Grad-CAM जांच के लिए 'पत्ती रोग जांच' पेज का उपयोग करें। सामान्य बचाव: संक्रमित पत्तियां हटाएं, नीम तेल (3-5 ml/L) छिड़कें और शाम को सिंचाई से बचें।",
            "kn": "ನಿಮ್ಮ ಎಲೆಯ ಫೋಟೋ ಸ್ವೀಕರಿಸಲಾಗಿದೆ. ನಿಖರ ರೋಗ ಪತ್ತೆ ಮತ್ತು Grad-CAM ಗಾಗಿ 'ಎಲೆ ರೋಗ ಪರೀಕ್ಷೆ' ಪುಟವನ್ನು ಬಳಸಿ. ಪ್ರಾಥಮಿಕ ಕ್ರಮ: ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆದುಹಾಕಿ ಮತ್ತು ಬೇವಿನ ಎಣ್ಣೆ (3-5 ml/L) ಸಿಂಪಡಿಸಿ.",
            "te": "మీ ఆకు ఫోటో అందింది. ఖచ్చితమైన వ్యాధి నిర్ధారణ మరియు Grad-CAM కోసం 'ఆకు వ్యాధి పరీక్ష' పేజీని ఉపయోగించండి. ప్రాథమిక జాగ్రత్తగా వేప నూనె (3-5 ml/L) పిచికారీ చేయండి.",
            "ta": "உங்கள் இலை புகைப்படம் பெறப்பட்டது. துல்லியமான நோய் கண்டறிதலுக்கு 'இலை நோய் சோதனை' பக்கத்தைப் பயன்படுத்தவும். முதற்கட்டமாக வேப்ப எண்ணெய் (3-5 ml/L) தெளிக்கவும்.",
        }.get(
            language,
            "Leaf photo received! For 38-class AI detection and Grad-CAM leaf highlight, try the Leaf Disease Scan tab. Meanwhile, prune affected leaves, avoid overhead evening watering, and consider Neem oil (3–5 ml/L) as a safe organic protectant.",
        )

    if any(k in lower for k in ["spray", "rain", "weather", "बारिश", "ಮಳೆ", "వర్షం", "மழை"]):
        return {
            "hi": "बारिश के मौसम में छिड़काव से बचें ताकि दवाई बह न जाए। अगले 48 घंटे सूखा होने पर ही सुबह या शाम छिड़काव करें।",
            "kn": "ಮಳೆ ಬರುವ ಮುನ್ಸೂಚನೆ ಇದ್ದರೆ ಸಿಂಪಡಣೆಯನ್ನು ಮುಂದೂಡಿ. ಒಣ ಹವಾಮಾನದಲ್ಲಿ ಬೆಳಿಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ಸಿಂಪಡಿಸಿ.",
            "te": "వర్షం వచ్చే అవకాశం ఉంటే పిచికారీ వాయిదా వేయండి. పొడి వాతావరణంలో ఉదయం లేదా సాయంత్రం పిచికారీ చేయండి.",
            "ta": "மழை வாய்ப்பு இருந்தால் தெளிப்பதை ஒத்திவைக்கவும். வறண்ட வானிலையில் காலை அல்லது மாலையில் தெளிக்கவும்.",
        }.get(
            language,
            "Check the 7-Day Weather tab before spraying. If rain is expected within 48 hours, delay fungicide/pesticide spraying so it does not wash off.",
        )

    if any(k in lower for k in ["fertilizer", "urea", "dap", "npk", "खाद", "ಗೊಬ್ಬರ", "ఎరువు", "உரம்"]):
        return {
            "hi": "यूरिया को 2-3 बार में बांटकर दें और बुवाई के समय DAP जड़ के पास डालें। संतुलित NPK के लिए 'उर्वरक गाइड' टैब देखें।",
            "kn": "ಯೂರಿಯಾವನ್ನು 2-3 ಹಂತಗಳಲ್ಲಿ ನೀಡಿ ಮತ್ತು ಬಿತ್ತನೆ ಸಮಯದಲ್ಲಿ DAP ಬಳಸಿ. ನಿಖರ ಪ್ರಮಾಣಕ್ಕಾಗಿ 'ರಸಗೊಬ್ಬರ ಮಾರ್ಗದರ್ಶಿ' ನೋಡಿ.",
            "te": "యూరియాను 2-3 దశల్లో వేయండి మరియు విత్తే సమయంలో DAP వాడండి. ఖచ్చితమైన మోతాదు కోసం 'ఎరువుల మార్గదర్శి' చూడండి.",
            "ta": "யூரியாவை 2-3 தவணைகளாக இடுங்கள், விதைப்பின் போது DAP பயன்படுத்தவும். துல்லியமான அளவிற்கு 'உர வழிகாட்டி' பார்க்கவும்.",
        }.get(
            language,
            "Apply nitrogen (Urea) in 2–3 split doses instead of all at once, and place DAP near the root zone at sowing. Use the Fertilizer Guide tab with your soil NPK values for exact kg/ha recommendations.",
        )

    return {
        "hi": "नमस्ते किसान भाई! मैं फसल सलाह, उर्वरक मात्रा, पत्ती रोग, मौसम और मंडी भाव में आपकी मदद कर सकता हूं। कृपया अपनी फसल या समस्या लिखें।",
        "kn": "ನಮಸ್ಕಾರ! ಬೆಳೆ ಸಲಹೆ, ರಸಗೊಬ್ಬರ, ಎಲೆ ರೋಗ, ಹವಾಮಾನ ಮತ್ತು ಮಂಡಿ ಬೆಲೆಗಳ ಬಗ್ಗೆ ನಾನು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ.",
        "te": "నమస్కారం! పంటల ఎంపిక, ఎరువులు, ఆకు వ్యాధులు, వాతావరణం మరియు మండీ ధరలపై నేను సహాయం చేయగలను. మీ ప్రశ్నను అడగండి.",
        "ta": "வணக்கம்! பயிர் ஆலோசனை, உரம், இலை நோய், வானிலை மற்றும் மண்டி விலைகள் குறித்து நான் உதவ முடியும். உங்கள் கேள்வியை கேளுங்கள்.",
    }.get(
        language,
        "Hello! I am KisanMitra. Ask me about crop selection, fertilizer dosage, leaf diseases (you can attach a leaf photo!), weather spraying windows, or mandi prices.",
    )


def _build_gemini_payload(
    message: str,
    language: str,
    farmer_location: str | None = None,
    image_bytes: bytes | None = None,
    image_mime: str | None = None,
) -> dict[str, Any]:
    parts: list[dict[str, Any]] = [{"text": message}]
    if image_bytes and image_mime:
        parts.append(
            {
                "inline_data": {
                    "mime_type": image_mime,
                    "data": base64.b64encode(image_bytes).decode("ascii"),
                }
            }
        )
    return {
        "system_instruction": {
            "parts": [{"text": build_farming_system_prompt(language, farmer_location)}]
        },
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 600},
    }


def _extract_gemini_text(raw: dict[str, Any]) -> str | None:
    candidates = raw.get("candidates") or []
    if not candidates:
        return None
    parts = candidates[0].get("content", {}).get("parts") or []
    texts = [p.get("text", "") for p in parts if p.get("text")]
    return "\n".join(texts).strip() or None


async def generate_chat_reply(
    db: Session,
    user: User | None,
    message: str,
    language: str = "en",
    session_id: str = "default",
    image_bytes: bytes | None = None,
    image_mime: str | None = None,
) -> ChatResponse:
    """Generate a multilingual farming reply via Gemini API (with offline/keyless fallback)."""
    has_image = bool(image_bytes)
    farmer_location = (
        ", ".join(p for p in [user.district, user.state] if p) if user else None
    )

    api_key = settings.GEMINI_API_KEY.strip()
    reply_text: str | None = None
    source = "fallback_assistant"

    if api_key:
        payload = _build_gemini_payload(
            message=message,
            language=language,
            farmer_location=farmer_location,
            image_bytes=image_bytes,
            image_mime=image_mime,
        )
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    GEMINI_API_URL,
                    params={"key": api_key},
                    json=payload,
                )
                resp.raise_for_status()
                reply_text = _extract_gemini_text(resp.json())
                if reply_text:
                    source = "gemini"
        except Exception:
            reply_text = None

    if not reply_text:
        reply_text = _fallback_chat_reply(message, language, has_image)

    if user is not None:
        db.add(
            ChatMessage(
                user_id=user.id,
                session_id=session_id,
                role="user",
                content=message,
                language=language,
                has_image=has_image,
            )
        )
        db.add(
            ChatMessage(
                user_id=user.id,
                session_id=session_id,
                role="assistant",
                content=reply_text,
                language=language,
                has_image=False,
            )
        )
        db.commit()

    return ChatResponse(
        session_id=session_id,
        reply=reply_text,
        language=language,
        source=source,
        has_image=has_image,
    )


def get_chat_history(
    db: Session, user_id: int, session_id: str = "default", limit: int = 50
) -> list[ChatMessage]:
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user_id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .limit(limit)
        .all()
    )
