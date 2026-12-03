"""Multilingual plant disease knowledge base & localized messages (en, hi, kn, te, ta)."""

from __future__ import annotations

from typing import Any

LOW_CONFIDENCE_MESSAGES: dict[str, str] = {
    "en": "Not sure, please upload a clearer photo of the affected leaf in good daylight.",
    "hi": "निश्चित नहीं है, कृपया दिन की अच्छी रोशनी में प्रभावित पत्ती की स्पष्ट फोटो अपलोड करें।",
    "kn": "ಖಚಿತವಾಗಿಲ್ಲ, ದಯವಿಟ್ಟು ಉತ್ತಮ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ರೋಗಪೀಡಿತ ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    "te": "ఖచ్చితంగా తెలియదు, దయచేసి మంచి వెలుతురులో ప్రభావిత ఆకు యొక్క స్పష్టమైన ఫోటోను అప్‌లోడ్ చేయండి.",
    "ta": "உறுதியாகத் தெரியவில்லை, தயவுசெய்து நல்ல பகல் வெளிச்சத்தில் பாதிக்கப்பட்ட இலையின் தெளிவான புகைப்படத்தை பதிவேற்றவும்.",
}

SEVERITY_LABELS: dict[str, dict[str, str]] = {
    "None (Healthy)": {
        "en": "None (Healthy)",
        "hi": "कोई नहीं (स्वस्थ)",
        "kn": "ಯಾವುದೂ ಇಲ್ಲ (ಆರೋಗ್ಯಕರ)",
        "te": "ఏమీ లేదు (ఆరోగ్యకరమైనది)",
        "ta": "இல்லை (ஆரோக்கியமானது)",
    },
    "Moderate": {
        "en": "Moderate",
        "hi": "मध्यम",
        "kn": "ಮಧ್ಯಮ",
        "te": "మధ్యస్థం",
        "ta": "மிதமானது",
    },
    "High": {
        "en": "High",
        "hi": "उच्च (गंभीर)",
        "kn": "ಹೆಚ್ಚು (ತೀವ್ರ)",
        "te": "ఎక్కువ (తీవ్రమైనది)",
        "ta": "அதிகம் (தீவிரமானது)",
    },
}

HEALTHY_TEMPLATE: dict[str, dict[str, Any]] = {
    "en": {
        "causes": "No visible fungal, bacterial, or viral infection detected on the leaf surface.",
        "organic_treatment": ["Continue regular compost/vermicompost nutrition and balanced watering."],
        "chemical_treatment": ["No fungicide or pesticide spray required."],
        "prevention_tips": [
            "Inspect leaves weekly for early spots or pests.",
            "Avoid waterlogging and maintain proper plant spacing.",
        ],
    },
    "hi": {
        "causes": "पत्ती की सतह पर कोई फफूंद, बैक्टीरिया या वायरल संक्रमण नहीं दिखा है।",
        "organic_treatment": ["नियमित जैविक खाद और संतुलित सिंचाई जारी रखें।"],
        "chemical_treatment": ["किसी रासायनिक छिड़काव की आवश्यकता नहीं है।"],
        "prevention_tips": [
            "हर सप्ताह पत्तियों की जांच करें।",
            "खेत में जलभराव न होने दें और पौधों के बीच उचित दूरी रखें।",
        ],
    },
    "kn": {
        "causes": "ಎಲೆಯ ಮೇಲೆ ಯಾವುದೇ ಶಿಲೀಂಧ್ರ, ಬ್ಯಾಕ್ಟೀರಿಯಾ ಅಥವಾ ವೈರಸ್ ಸೋಂಕು ಕಂಡುಬಂದಿಲ್ಲ.",
        "organic_treatment": ["ನಿಯಮಿತ ಸಾವಯವ ಗೊಬ್ಬರ ಮತ್ತು ಸಮತೋಲಿತ ನೀರಾವರಿ ಮುಂದುವರಿಸಿ."],
        "chemical_treatment": ["ಯಾವುದೇ ರಾಸಾಯನಿಕ ಸಿಂಪಡಣೆ ಅಗತ್ಯವಿಲ್ಲ."],
        "prevention_tips": [
            "ವಾರಕ್ಕೊಮ್ಮೆ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
            "ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಳ್ಳಿ ಮತ್ತು ಸಸಿಗಳ ನಡುವೆ ಅಂತರ ಕಾಪಾಡಿ.",
        ],
    },
    "te": {
        "causes": "ఆకుపై ఎటువంటి ఫంగల్, బ్యాక్టీరియల్ లేదా వైరల్ ఇన్ఫెక్షన్ కనిపించలేదు.",
        "organic_treatment": ["క్రమం తప్పకుండా సేంద్రీయ ఎరువులు మరియు సమతుల్య నీటిపారుదల కొనసాగించండి."],
        "chemical_treatment": ["ఎటువంటి రసాయన పిచికారీ అవసరం లేదు."],
        "prevention_tips": [
            "ప్రతి వారం ఆకులను పరిశీలించండి.",
            "నీరు నిల్వ ఉండకుండా చూడండి మరియు మొక్కల మధ్య సరైన దూరం పాటించండి.",
        ],
    },
    "ta": {
        "causes": "இலையில் பூஞ்சை, பாக்டீரியா அல்லது வைரஸ் தொற்று எதுவும் காணப்படவில்லை.",
        "organic_treatment": ["வழக்கமான இயற்கை உரம் மற்றும் சீரான நீர்ப்பாசனத்தைத் தொடரவும்."],
        "chemical_treatment": ["எந்த ரசாயனத் தெளிப்பும் தேவையில்லை."],
        "prevention_tips": [
            "வாரந்தோறும் இலைகளை பரிசோதிக்கவும்.",
            "நீர் தேங்காமல் பார்த்துக் கொண்டு பயிர்களுக்கு இடையே இடைவெளி விடவும்.",
        ],
    },
}

# Specific curated knowledge for major diseases across PlantVillage classes
DISEASE_KB: dict[str, dict[str, Any]] = {
    "Tomato___Late_blight": {
        "severity": "High",
        "causes": "Oomycete pathogen Phytophthora infestans spreading rapidly in cool, wet, humid weather.",
        "organic_treatment": [
            "Remove and destroy heavily infected leaves away from the field.",
            "Spray Trichoderma viride or copper oxychloride (organic-approved) early.",
        ],
        "chemical_treatment": [
            "Apply Mancozeb 75% WP (2.5 g/L) or Metalaxyl + Mancozeb (2 g/L) at 7–10 day intervals.",
        ],
        "prevention_tips": [
            "Avoid overhead irrigation late in the evening.",
            "Use resistant varieties and ensure good airflow between rows.",
        ],
    },
    "Tomato___Early_blight": {
        "severity": "Moderate",
        "causes": "Fungus Alternaria solani thriving in warm humid conditions and splashed soil.",
        "organic_treatment": [
            "Prune lower infected leaves and spray Neem oil (3–5 ml/L).",
            "Apply Bacillus subtilis bio-fungicide.",
        ],
        "chemical_treatment": [
            "Spray Chlorothalonil (2 g/L) or Azoxystrobin (1 ml/L) as recommended.",
        ],
        "prevention_tips": [
            "Mulch soil around stems to prevent rain splash.",
            "Follow 2–3 year crop rotation away from tomato/potato.",
        ],
    },
    "Potato___Late_blight": {
        "severity": "High",
        "causes": "Phytophthora infestans favored by cool nights, fog, and prolonged leaf wetness.",
        "organic_treatment": [
            "Destroy infected foliage immediately and hill soil around tubers.",
            "Spray copper-based bio-protectants before rain.",
        ],
        "chemical_treatment": [
            "Spray Cymoxanil + Mancozeb (2.5 g/L) or Dimethomorph + Mancozeb.",
        ],
        "prevention_tips": [
            "Plant certified disease-free seed tubers.",
            "Ensure field drainage and avoid excessive nitrogen.",
        ],
    },
    "Potato___Early_blight": {
        "severity": "Moderate",
        "causes": "Alternaria solani affecting older leaves under warm, alternating wet/dry weather.",
        "organic_treatment": ["Apply Neem extract or Trichoderma foliar spray."],
        "chemical_treatment": ["Spray Mancozeb (2.5 g/L) or Difenoconazole (0.5 ml/L)."],
        "prevention_tips": ["Maintain balanced potassium nutrition and remove crop debris."],
    },
    "Corn_(maize)___Common_rust_": {
        "severity": "Moderate",
        "causes": "Fungus Puccinia sorghi producing reddish-brown pustules in cool humid weather.",
        "organic_treatment": ["Remove severely affected lower leaves; apply sulfur dust where safe."],
        "chemical_treatment": ["Spray Propiconazole (1 ml/L) or Azoxystrobin if infection is early."],
        "prevention_tips": ["Grow rust-resistant maize hybrids and sow on recommended dates."],
    },
    "Corn_(maize)___Northern_Leaf_Blight": {
        "severity": "High",
        "causes": "Exserohilum turcicum fungus surviving in infected maize residue.",
        "organic_treatment": ["Deep plow crop residues and spray Trichoderma formulation."],
        "chemical_treatment": ["Spray Mancozeb (2.5 g/L) or Propiconazole (1 ml/L) at first lesion."],
        "prevention_tips": ["Rotate with legumes and choose tolerant hybrids."],
    },
    "Apple___Apple_scab": {
        "severity": "Moderate",
        "causes": "Fungus Venturia inaequalis overwintering in fallen leaves and spreading in spring rain.",
        "organic_treatment": ["Collect and compost fallen leaves; apply wettable sulfur (2 g/L)."],
        "chemical_treatment": ["Spray Captan (2 g/L) or Myclobutanil at bud break/petal fall."],
        "prevention_tips": ["Prune canopy for sunlight penetration and rapid drying."],
    },
    "Grape___Black_rot": {
        "severity": "High",
        "causes": "Fungus Guignardia bidwellii infecting leaves and berries during warm wet periods.",
        "organic_treatment": ["Remove mummified berries and pruned canes; apply copper spray."],
        "chemical_treatment": ["Spray Mancozeb or Myclobutanil before bloom and post-bloom."],
        "prevention_tips": ["Trellis vines to maximize airflow and sunlight."],
    },
}

LANG_PREFIX_NOTE: dict[str, dict[str, str]] = {
    "hi": {
        "organic_prefix": "जैविक उपचार: ",
        "chemical_prefix": "रासायनिक उपचार: ",
        "prevention_prefix": "बचाव: ",
        "cause_prefix": "मुख्य कारण: ",
    },
    "kn": {
        "organic_prefix": "ಸಾವಯವ ಚಿಕಿತ್ಸೆ: ",
        "chemical_prefix": "ರಾಸಾಯನಿಕ ಚಿಕಿತ್ಸೆ: ",
        "prevention_prefix": "ತಡೆಗಟ್ಟುವಿಕೆ: ",
        "cause_prefix": "ಕಾರಣ: ",
    },
    "te": {
        "organic_prefix": "సేంద్రీయ చికిత్స: ",
        "chemical_prefix": "రసాయన చికిత్స: ",
        "prevention_prefix": "నివారణ: ",
        "cause_prefix": "కారణం: ",
    },
    "ta": {
        "organic_prefix": "இயற்கை சிகிச்சை: ",
        "chemical_prefix": "ரசாயன சிகிச்சை: ",
        "prevention_prefix": "தடுப்பு: ",
        "cause_prefix": "காரணம்: ",
    },
}


def format_class_display_name(class_name: str) -> str:
    return class_name.replace("___", " — ").replace("_", " ").strip()


def get_low_confidence_message(language: str) -> str:
    return LOW_CONFIDENCE_MESSAGES.get(language, LOW_CONFIDENCE_MESSAGES["en"])


def _infer_pathogen_guidance(class_name: str) -> dict[str, Any]:
    lower = class_name.lower()
    if "virus" in lower or "greening" in lower or "haunglongbing" in lower:
        return {
            "severity": "High",
            "causes": "Viral or vector-transmitted infection (often spread by whiteflies, aphids, or psyllids).",
            "organic_treatment": [
                "Uproot and safely destroy severely infected plants to stop spread.",
                "Spray Neem oil (3–5 ml/L) and install yellow sticky traps to control insect vectors.",
            ],
            "chemical_treatment": [
                "Control insect vectors using Imidacloprid (0.3 ml/L) or Thiamethoxam as advised locally.",
            ],
            "prevention_tips": [
                "Use virus-free seedlings and insect-proof nursery nets.",
                "Remove weed hosts around field borders.",
            ],
        }
    if "bacterial" in lower:
        return {
            "severity": "Moderate",
            "causes": "Bacterial pathogen entering through stomata or leaf wounds during rain and high humidity.",
            "organic_treatment": [
                "Avoid working in the field when foliage is wet.",
                "Apply copper hydroxide or Pseudomonas fluorescens bio-spray.",
            ],
            "chemical_treatment": [
                "Spray Streptocycline (0.1 g/L) + Copper Oxychloride (2.5 g/L) per label guidance.",
            ],
            "prevention_tips": [
                "Use disease-free treated seed and sanitize pruning tools.",
                "Switch from overhead sprinkler to drip irrigation.",
            ],
        }
    if "mite" in lower:
        return {
            "severity": "Moderate",
            "causes": "Two-spotted spider mites feeding on leaf undersides, especially in hot dry weather.",
            "organic_treatment": [
                "Wash leaf undersides with water jet and spray Neem oil or insecticidal soap.",
            ],
            "chemical_treatment": [
                "Apply Spiromesifen or Abamectin acaricide if mite population exceeds threshold.",
            ],
            "prevention_tips": [
                "Avoid drought stress and conserve predatory mites.",
            ],
        }
    return {
        "severity": "Moderate",
        "causes": "Fungal leaf pathogen favored by moisture on foliage and dense canopy.",
        "organic_treatment": [
            "Prune severely infected leaves and spray Neem oil or Trichoderma bio-fungicide.",
            "Apply wettable sulfur or copper oxychloride where crop-safe.",
        ],
        "chemical_treatment": [
            "Spray a broad-spectrum fungicide such as Mancozeb (2 g/L) or Azoxystrobin per local agriculture guidelines.",
        ],
        "prevention_tips": [
            "Ensure good air circulation, drip irrigation, and 2-year crop rotation.",
            "Clear infected crop residue after harvest.",
        ],
    }


def get_disease_details(class_name: str, language: str = "en") -> dict[str, Any]:
    """Return structured disease diagnosis, treatment, and prevention in the selected language."""
    display_name = format_class_display_name(class_name)
    lang = language if language in {"en", "hi", "kn", "te", "ta"} else "en"

    if "healthy" in class_name.lower():
        tpl = HEALTHY_TEMPLATE.get(lang, HEALTHY_TEMPLATE["en"])
        return {
            "name": display_name,
            "severity": SEVERITY_LABELS["None (Healthy)"][lang],
            "causes": tpl["causes"],
            "organic_treatment": tpl["organic_treatment"],
            "chemical_treatment": tpl["chemical_treatment"],
            "prevention_tips": tpl["prevention_tips"],
        }

    base = DISEASE_KB.get(class_name) or _infer_pathogen_guidance(class_name)
    sev_en = base["severity"]
    sev_localized = SEVERITY_LABELS.get(sev_en, {}).get(lang, sev_en)

    if lang == "en":
        return {
            "name": display_name,
            "severity": sev_localized,
            "causes": base["causes"],
            "organic_treatment": base["organic_treatment"],
            "chemical_treatment": base["chemical_treatment"],
            "prevention_tips": base["prevention_tips"],
        }

    notes = LANG_PREFIX_NOTE[lang]
    return {
        "name": display_name,
        "severity": sev_localized,
        "causes": f"{notes['cause_prefix']}{base['causes']}",
        "organic_treatment": [f"{notes['organic_prefix']}{item}" for item in base["organic_treatment"]],
        "chemical_treatment": [f"{notes['chemical_prefix']}{item}" for item in base["chemical_treatment"]],
        "prevention_tips": [f"{notes['prevention_prefix']}{item}" for item in base["prevention_tips"]],
    }
