"""
Local nutrition / health information assistant for Vitscan AI.
Educational only — not a substitute for professional diagnosis or treatment.
Optional: set OPENAI_API_KEY for broader answers via OpenAI (network required).
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from html import unescape
from urllib.parse import quote, urlparse
import urllib.error
import urllib.request
from typing import Any

# Longer / more specific phrases must match before shorter ones (handled by sort).
_KB: list[dict[str, Any]] = [
    # Urgent — safety first
    {
        "keys": (
            "suicide",
            "kill myself",
            "want to die",
            "end my life",
            "self harm",
            "self-harm",
        ),
        "topic": "crisis",
        "answer": (
            "If you are thinking about harming yourself or feel unsafe, please reach out immediately "
            "to local emergency services or a crisis line in your country. In the U.S., you can call or text 988 "
            "(Suicide & Crisis Lifeline). You deserve support, and trained people are available to help right now."
        ),
    },
    {
        "keys": (
            "stroke",
            "facial droop",
            "slurred speech",
            "sudden weakness one side",
            "worst headache of my life",
        ),
        "topic": "urgent",
        "answer": (
            "Sudden neurological symptoms or a sudden severe headache can be emergencies. "
            "Seek emergency care immediately (call your local emergency number). Do not wait for an app response."
        ),
    },
    {
        "keys": (
            "chest pain",
            "crushing chest",
            "pain radiating to arm",
            "shortness of breath severe",
            "cannot breathe",
        ),
        "topic": "urgent",
        "answer": (
            "Severe chest pain, trouble breathing, or pain spreading to the arm or jaw can be life-threatening. "
            "Call emergency services now. This assistant cannot assess emergencies."
        ),
    },
    {
        "keys": ("severe bleeding", "coughing blood", "blood in stool", "black stool"),
        "topic": "urgent",
        "answer": (
            "Significant bleeding or blood in stool or sputum needs urgent medical evaluation. "
            "Seek emergency care or an urgent clinic as appropriate."
        ),
    },
    # Vitamins & minerals — common questions
    {
        "keys": ("vitamin d", "vit d", "vitamin-d"),
        "topic": "vitamin_d",
        "answer": (
            "Vitamin D supports bone health and immune function. Safe general approaches include sensible sun exposure "
            "(where appropriate), fatty fish, fortified dairy or plant milks, and eggs. "
            "Doses vary by age and blood levels — a clinician can recommend testing and supplementation if needed."
        ),
    },
    {
        "keys": ("vitamin c", "ascorbic acid", "ascorbic", "vit c"),
        "topic": "vitamin_c",
        "answer": (
            "Vitamin C is found in citrus, berries, peppers, tomatoes, and broccoli. It helps iron absorption from plant foods. "
            "Very high doses can cause stomach upset; discuss supplements with a healthcare provider if you have kidney issues."
        ),
    },
    {
        "keys": ("vitamin b12", "b12", "cobalamin"),
        "topic": "b12",
        "answer": (
            "B12 is important for nerves and blood cells. Sources include meat, fish, eggs, dairy, and fortified foods. "
            "Vegans often need fortified foods or supplements. Deficiency is confirmed with blood tests; "
            "injections are sometimes used if absorption is poor."
        ),
    },
    {
        "keys": ("folate", "folic acid", "vitamin b9"),
        "topic": "folate",
        "answer": (
            "Folate supports cell division and is critical in pregnancy for neural tube development. "
            "Leafy greens, legumes, and fortified grains are good sources. "
            "Prenatal vitamins typically include folic acid — use clinician guidance in pregnancy."
        ),
    },
    {
        "keys": ("iron deficiency", "low iron", "anemia iron"),
        "topic": "iron",
        "answer": (
            "Iron-rich foods include lean meats, beans, lentils, spinach, and fortified cereals. "
            "Pair plant iron with vitamin C to improve absorption. Confirm deficiency with blood tests before high-dose supplements."
        ),
    },
    {
        "keys": ("iron", "ferritin", "hemoglobin"),
        "topic": "iron",
        "answer": (
            "Iron supports hemoglobin and energy. Animal sources (heme iron) are absorbed well; "
            "plant sources benefit from vitamin C. Menstruation, pregnancy, and GI bleeding can increase needs. "
            "Diagnosis and dosing should be guided by a clinician."
        ),
    },
    {
        "keys": ("calcium", "bone health", "osteoporosis"),
        "topic": "calcium",
        "answer": (
            "Calcium and vitamin D work together for bones. Dairy, fortified plant milks, tofu, almonds, and leafy greens contribute. "
            "Weight-bearing exercise also helps bone density. Osteoporosis management is individualized — ask your clinician."
        ),
    },
    {
        "keys": ("magnesium", "mg supplement"),
        "topic": "magnesium",
        "answer": (
            "Magnesium is in nuts, seeds, whole grains, and leafy greens. It plays a role in muscle and nerve function. "
            "Supplements can interact with some medications; check with a pharmacist or doctor."
        ),
    },
    {
        "keys": ("zinc", "zinc deficiency"),
        "topic": "zinc",
        "answer": (
            "Zinc supports immunity and wound healing. Meat, shellfish, beans, and nuts contain zinc. "
            "Long-term high-dose zinc can affect copper balance — use supplements only as directed."
        ),
    },
    {
        "keys": ("iodine", "thyroid iodine"),
        "topic": "iodine",
        "answer": (
            "Iodine is needed for thyroid hormone. Iodized salt, seafood, and dairy are common sources. "
            "Both deficiency and excess can affect the thyroid — follow medical advice if you have thyroid disease."
        ),
    },
    {
        "keys": ("vitamin a", "retinol", "beta carotene"),
        "topic": "vitamin_a",
        "answer": (
            "Vitamin A supports vision and immunity (beta-carotene from plants; preformed A from animal sources). "
            "High-dose vitamin A supplements can be toxic, especially in pregnancy — only use as prescribed."
        ),
    },
    {
        "keys": ("vitamin e", "tocopherol"),
        "topic": "vitamin_e",
        "answer": (
            "Vitamin E is an antioxidant in nuts, seeds, and oils. Deficiency is uncommon in healthy diets. "
            "High-dose supplements may increase bleeding risk with some conditions or drugs."
        ),
    },
    {
        "keys": ("vitamin k", "vitamin k2"),
        "topic": "vitamin_k",
        "answer": (
            "Vitamin K helps blood clotting and bone proteins. Green leafy vegetables are rich sources. "
            "If you take warfarin, keep vitamin K intake consistent and follow your clinician's monitoring plan."
        ),
    },
    {
        "keys": ("omega", "omega-3", "fish oil", "dha", "epa"),
        "topic": "omega3",
        "answer": (
            "Omega-3 fatty acids (EPA/DHA from fish; ALA from flax, chia, walnuts) support heart and brain health discussions with providers. "
            "Fish oil can interact with blood thinners — ask your doctor if you take anticoagulants."
        ),
    },
    {
        "keys": ("protein", "how much protein"),
        "topic": "protein",
        "answer": (
            "Protein needs depend on body size, age, and activity. Sources include legumes, dairy, eggs, fish, poultry, meat, and soy. "
            "Spread intake across meals; kidney disease may require individualized limits."
        ),
    },
    {
        "keys": ("fiber", "constipation diet", "bowel regular"),
        "topic": "fiber",
        "answer": (
            "Fiber supports digestion and cholesterol. Increase gradually with fruits, vegetables, whole grains, and legumes, "
            "and drink adequate fluids. Sudden large increases can cause bloating."
        ),
    },
    {
        "keys": ("hydration", "dehydration", "how much water"),
        "topic": "hydration",
        "answer": (
            "Fluid needs vary with climate, activity, and health. Pale urine is a simple rough guide for adequacy. "
            "Certain heart or kidney conditions require fluid limits — follow your clinician's plan."
        ),
    },
    {
        "keys": ("diabetes", "blood sugar", "glucose", "a1c", "insulin"),
        "topic": "diabetes",
        "answer": (
            "Diabetes management is individualized: diet pattern, activity, medications, and monitoring. "
            "Emphasize vegetables, lean proteins, and controlled carbohydrates consistent with your care team. "
            "Seek urgent care for confusion, vomiting, or very high sugars with illness."
        ),
    },
    {
        "keys": ("blood pressure", "hypertension", "high bp"),
        "topic": "hypertension",
        "answer": (
            "Lifestyle measures often discussed include sodium moderation, DASH-style eating patterns, activity, sleep, and weight management. "
            "Medication decisions belong with your clinician; home BP monitoring can help track trends."
        ),
    },
    {
        "keys": ("cholesterol", "ldl", "hdl", "lipid"),
        "topic": "lipids",
        "answer": (
            "Heart-healthy patterns emphasize fiber, unsaturated fats (olive oil, nuts, fish), and limiting trans fats and excess saturated fat. "
            "Statins and other drugs are prescribed based on overall risk — discuss numbers with your doctor."
        ),
    },
    {
        "keys": ("heartburn", "gerd", "acid reflux"),
        "topic": "gerd",
        "answer": (
            "Smaller meals, avoiding late eating, limiting triggers (spicy, fatty, caffeine, alcohol for some), and elevating the head of the bed may help. "
            "Persistent symptoms, weight loss, or trouble swallowing need medical evaluation."
        ),
    },
    {
        "keys": ("headache", "migraine"),
        "topic": "headache",
        "answer": (
            "Tension headaches often improve with hydration, sleep regularity, stress reduction, and OTC analgesics as labeled. "
            "Sudden worst-ever headache, fever with stiff neck, or new neurological symptoms need urgent care."
        ),
    },
    {
        "keys": ("fever", "temperature"),
        "topic": "fever",
        "answer": (
            "Fever can accompany infections. Rest, fluids, and fever reducers as appropriate for age (follow label/pediatric guidance). "
            "Seek care for high persistent fever, breathing difficulty, confusion, or concerning symptoms."
        ),
    },
    {
        "keys": ("cough", "cold", "flu", "influenza"),
        "topic": "respiratory",
        "answer": (
            "Most viral upper respiratory illnesses are self-limited: fluids, rest, honey for adults (not infants), saline rinses. "
            "See a clinician for trouble breathing, chest pain, high fever, or symptoms lasting longer than expected."
        ),
    },
    {
        "keys": ("allergy", "allergic reaction", "rash itch"),
        "topic": "allergy",
        "answer": (
            "Mild itching or hives may respond to antihistamines as directed. "
            "Swelling of lips/tongue, wheezing, or dizziness after exposure can be anaphylaxis — use emergency services."
        ),
    },
    {
        "keys": ("sleep", "insomnia"),
        "topic": "sleep",
        "answer": (
            "Sleep hygiene: consistent schedule, dark cool room, limit screens before bed, reduce late caffeine/alcohol. "
            "Chronic insomnia or snoring with daytime sleepiness warrants medical evaluation."
        ),
    },
    {
        "keys": ("stress", "anxiety", "panic"),
        "topic": "mental_health",
        "answer": (
            "Stress and anxiety are common. Breathing exercises, activity, sleep, and counseling can help. "
            "If anxiety interferes with daily life or you have thoughts of self-harm, seek professional support promptly."
        ),
    },
    {
        "keys": ("depression", "feel sad"),
        "topic": "mental_health",
        "answer": (
            "Depression is treatable. Psychotherapy, lifestyle supports, and sometimes medications help many people. "
            "If you feel unsafe, contact a crisis line or emergency services immediately."
        ),
    },
    {
        "keys": ("pregnancy", "pregnant", "breastfeeding", "lactation"),
        "topic": "pregnancy",
        "answer": (
            "Nutrient needs change in pregnancy and breastfeeding (e.g., folate, iron, iodine, DHA often discussed). "
            "Avoid alcohol; limit high-mercury fish; take prenatal vitamins only as prescribed. Always follow your obstetric provider."
        ),
    },
    {
        "keys": ("child nutrition", "toddler eat", "kids vitamin"),
        "topic": "pediatrics",
        "answer": (
            "Children need balanced meals with growth-appropriate portions. Routine pediatric visits track growth charts. "
            "Supplements are usually unnecessary if diet is varied — ask your pediatrician before giving adult products."
        ),
    },
    {
        "keys": ("elderly nutrition", "senior diet", "aging nutrition"),
        "topic": "geriatrics",
        "answer": (
            "Older adults may need more protein, vitamin B12, calcium, and vitamin D attention; appetite and dentition matter. "
            "Polypharmacy increases interaction risk — review supplements with a clinician or pharmacist."
        ),
    },
    {
        "keys": ("antibiotic", "antibiotics"),
        "topic": "antibiotics",
        "answer": (
            "Antibiotics treat bacterial infections, not viruses. Finish prescribed courses unless your prescriber says otherwise. "
            "Probiotics may help some people with antibiotic-associated GI upset — discuss with your clinician."
        ),
    },
    {
        "keys": ("kidney", "renal", "dialysis"),
        "topic": "kidney",
        "answer": (
            "Kidney disease often requires individualized limits on sodium, potassium, phosphorus, and fluids. "
            "Do not guess supplement doses — work with a nephrologist and renal dietitian."
        ),
    },
    {
        "keys": ("liver", "hepatitis", "cirrhosis"),
        "topic": "liver",
        "answer": (
            "Liver health benefits from limiting alcohol, maintaining healthy weight, and cautious use of medications and supplements. "
            "Jaundice, dark urine, or severe abdominal pain need medical evaluation."
        ),
    },
    {
        "keys": ("thyroid", "hypothyroid", "hyperthyroid"),
        "topic": "thyroid",
        "answer": (
            "Thyroid disorders are diagnosed with blood tests and sometimes imaging. Treatment is individualized (e.g., levothyroxine). "
            "Iodine needs differ by condition — follow endocrinology advice."
        ),
    },
    {
        "keys": ("arthritis", "joint pain", "osteoarthritis"),
        "topic": "joints",
        "answer": (
            "Weight management, low-impact exercise, and strength training often help joint symptoms. "
            "Inflammatory arthritis needs rheumatology evaluation — do not rely on supplements alone."
        ),
    },
    {
        "keys": ("skin", "acne", "eczema", "dermatitis"),
        "topic": "skin",
        "answer": (
            "Gentle skin care, moisturizers, and sun protection are baseline. Persistent or severe skin disease should be seen by a clinician "
            "or dermatologist; many conditions have specific treatments."
        ),
    },
    {
        "keys": ("weight loss", "lose weight", "obesity"),
        "topic": "weight",
        "answer": (
            "Sustainable changes combine dietary pattern, activity, sleep, and behavior supports. "
            "Unintentional weight loss or rapid loss with other symptoms needs medical evaluation."
        ),
    },
    {
        "keys": ("exercise", "workout", "physical activity"),
        "topic": "exercise",
        "answer": (
            "Most adults benefit from regular aerobic activity plus strength training, scaled to ability and conditions. "
            "If you have heart symptoms or risk, ask your clinician before intense new programs."
        ),
    },
    {
        "keys": ("alcohol", "drinking", "hangover"),
        "topic": "alcohol",
        "answer": (
            "Lower-risk drinking limits vary by guideline; pregnancy and certain medications mean zero alcohol. "
            "Seek help if drinking feels out of control — primary care and addiction services can assist."
        ),
    },
    {
        "keys": ("smoking", "quit smoking", "tobacco", "vape"),
        "topic": "smoking",
        "answer": (
            "Stopping smoking reduces heart and cancer risks; nicotine replacement and medications can double success rates with support. "
            "Ask your clinician about cessation programs."
        ),
    },
    {
        "keys": ("supplement", "multivitamin", "interact with medication"),
        "topic": "supplements",
        "answer": (
            "Supplements can interact with prescriptions (e.g., warfarin, thyroid meds, seizure meds). "
            "Bring a full list to your pharmacist or doctor; 'natural' does not always mean safe."
        ),
    },
    {
        "keys": ("report", "my report"),
        "topic": "app",
        "answer": (
            "In this app, reports store prediction summaries, confidence, safety notes, tracking status, and related image outputs. "
            "Open 'View Reports' from the navigation to review saved analyses."
        ),
    },
    {
        "keys": ("tracking", "trend"),
        "topic": "app",
        "answer": (
            "Tracking compares repeated analyses for the same patient to label trends such as improving, worsening, or stable. "
            "Use the Tracking page to review timelines."
        ),
    },
    {
        "keys": ("image quality", "photo quality", "camera"),
        "topic": "app",
        "answer": (
            "The app can enhance low-light images before analysis and records quality scores. "
            "Use good lighting and a steady, well-framed photo for more reliable results."
        ),
    },
]

# Word-overlap fallback buckets (any word match triggers).
_TOPIC_FALLBACKS: list[tuple[frozenset[str], str, str]] = [
    (
        frozenset({"pain", "hurt", "ache", "sore"}),
        "symptom",
        "Pain has many causes. Note onset, location, severity, and associated symptoms. "
        "Seek urgent care for severe, sudden, or worsening pain, especially with fever, neurological signs, or after injury.",
    ),
    (
        frozenset({"nausea", "vomit", "diarrhea", "stomach"}),
        "digestive",
        "Gastrointestinal symptoms often need hydration and rest. "
        "Seek care for blood in stool, severe dehydration, high fever, severe abdominal pain, or symptoms persisting beyond a few days.",
    ),
    (
        frozenset({"rash", "itch", "hives"}),
        "skin",
        "New widespread rashes, blistering, mouth involvement, or breathing problems should be evaluated promptly. "
        "Otherwise, gentle skin care and antihistamines may help mild cases — a clinician can identify the cause.",
    ),
    (
        frozenset({"medicine", "drug", "medication", "prescription", "side effect"}),
        "medications",
        "Medication questions are best answered by your prescriber or pharmacist, who can review interactions, dosing, and side effects. "
        "Do not stop prescribed drugs without medical advice.",
    ),
    (
        frozenset({"test", "lab", "blood test", "results"}),
        "labs",
        "Lab results are interpreted in clinical context. If you have numbers you do not understand, ask the ordering clinician what they mean "
        "and what follow-up is needed.",
    ),
]

_OPENAI_SYSTEM = (
    "You are a careful health information assistant inside an educational demo app. "
    "You are NOT a doctor. Give concise, evidence-aligned general information. "
    "Always encourage seeing a qualified clinician for diagnosis, treatment, emergencies, or medication changes. "
    "Never provide specific diagnoses or prescribe drugs/doses. "
    "If the user describes an emergency, tell them to call local emergency services immediately."
)

_WEB_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36"
)
_TRUSTED_MEDICAL_DOMAINS = (
    "medlineplus.gov",
    "nih.gov",
    "cdc.gov",
    "who.int",
    "nhs.uk",
    "mayoclinic.org",
    "msdmanuals.com",
)


def normalize_text(value: str) -> str:
    if not value or not value.strip():
        return ""
    # NFKC helps when users paste text with compatibility / lookalike characters.
    folded = unicodedata.normalize("NFKC", value.strip().lower())
    # Map common Cyrillic letters that look like Latin (IME mix-ups) for matching only.
    _lookalikes = str.maketrans(
        {
            "\u0430": "a",
            "\u0441": "c",
            "\u0435": "e",
            "\u043e": "o",
            "\u0440": "p",
            "\u0445": "x",
        }
    )
    folded = folded.translate(_lookalikes)
    return " ".join(folded.split())


def _sort_kb() -> list[dict[str, Any]]:
    def key(entry: dict[str, Any]) -> tuple[int, int]:
        keys = entry["keys"]
        longest = max(len(k) for k in keys) if keys else 0
        return (-longest, -len(keys))

    return sorted(_KB, key=key)


_SORTED_KB = _sort_kb()


def _entry_by_topic(topic: str) -> dict[str, Any] | None:
    for entry in _KB:
        if entry["topic"] == topic:
            return entry
    return None


# Second pass when substring keys miss (unicode lookalikes, spacing, or shorthand like "vit c").
_REGEX_TOPIC: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(vitamin\s*b\s*12|vit\s*b?\s*12|cobalamin)\b", re.I), "b12"),
    (re.compile(r"\b(vitamin\s*c|vit\s*c|vitaminc|ascorb(ic|ic acid)?)\b", re.I), "vitamin_c"),
    (re.compile(r"\b(vitamin\s*d|vit\s*d|vitamin-d|colecalciferol)\b", re.I), "vitamin_d"),
    (re.compile(r"\b(vitamin\s*a|vit\s*a|retinol|beta-?carotene)\b", re.I), "vitamin_a"),
    (re.compile(r"\b(vitamin\s*e|vit\s*e|tocopherol)\b", re.I), "vitamin_e"),
    (re.compile(r"\b(vitamin\s*k|vit\s*k|vitamin\s*k2)\b", re.I), "vitamin_k"),
]


def _local_answer(text: str) -> dict[str, object]:
    for entry in _SORTED_KB:
        for phrase in entry["keys"]:
            if phrase in text:
                return {"answer": entry["answer"], "topic": entry["topic"]}

    for pattern, topic in _REGEX_TOPIC:
        if pattern.search(text):
            hit = _entry_by_topic(topic)
            if hit:
                return {"answer": hit["answer"], "topic": hit["topic"]}

    words = frozenset(re.findall(r"[a-z0-9]+", text))
    for bucket, topic, answer in _TOPIC_FALLBACKS:
        if words & bucket:
            return {"answer": answer, "topic": topic}

    return {
        "answer": (
            "I can share general wellness and nutrition education, but I cannot examine you or replace a clinician. "
            "For symptoms that are new, severe, or worrying, contact a qualified healthcare professional or urgent/emergency services. "
            "Try rephrasing with a specific topic (for example a vitamin name, sleep, blood pressure, or digestion), "
            "or use the app's image analysis and reports for the demo features."
        ),
        "topic": "general",
    }


def _openai_answer(question: str, api_key: str) -> str:
    payload = {
        "model": os.environ.get("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": _OPENAI_SYSTEM},
            {"role": "user", "content": question},
        ],
        "max_tokens": 700,
        "temperature": 0.6,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    return raw["choices"][0]["message"]["content"].strip()


def _http_get(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": _WEB_USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def _clean_html_text(value: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", value)
    cleaned = unescape(cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _looks_medical_question(text: str) -> bool:
    medical_keywords = {
        "symptom", "pain", "doctor", "medicine", "medication", "disease", "fever", "cough",
        "headache", "vitamin", "deficiency", "infection", "blood", "pressure", "diabetes",
        "heart", "cholesterol", "thyroid", "pregnancy", "anemia", "sleep", "anxiety",
        "depression", "rash", "diet", "nutrition", "supplement", "health", "medical",
    }
    words = set(re.findall(r"[a-z0-9]+", text))
    return bool(words & medical_keywords)


def _extract_search_query(text: str) -> str:
    simplified = re.sub(
        r"\b(what is|what are|tell me about|can you explain|how to|how do i|symptoms of|treatment for|causes of)\b",
        " ",
        text,
        flags=re.I,
    )
    simplified = re.sub(r"\s+", " ", simplified).strip(" ?.")
    return simplified or text


def _is_trusted_result(url: str) -> bool:
    hostname = (urlparse(url).hostname or "").lower()
    return any(hostname == domain or hostname.endswith(f".{domain}") for domain in _TRUSTED_MEDICAL_DOMAINS)


def _search_medical_result(question: str) -> dict[str, str] | None:
    query = quote(f"{_extract_search_query(question)} medical")
    html = _http_get(f"https://html.duckduckgo.com/html/?q={query}")
    matches = re.findall(
        r'<a[^>]+class="result__a"[^>]+href="(.*?)"[^>]*>(.*?)</a>',
        html,
        flags=re.I | re.S,
    )
    for raw_url, raw_title in matches:
        url = unescape(raw_url)
        title = _clean_html_text(raw_title)
        if url.startswith("//"):
            url = f"https:{url}"
        if not url.startswith("http"):
            continue
        if _is_trusted_result(url):
            return {"url": url, "title": title}
    return None


def _extract_page_summary(html: str) -> str:
    meta_match = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        html,
        flags=re.I | re.S,
    )
    if meta_match:
        return _clean_html_text(meta_match.group(1))

    og_match = re.search(
        r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\'](.*?)["\']',
        html,
        flags=re.I | re.S,
    )
    if og_match:
        return _clean_html_text(og_match.group(1))

    para_match = re.search(r"<p[^>]*>(.*?)</p>", html, flags=re.I | re.S)
    if para_match:
        return _clean_html_text(para_match.group(1))
    return ""


def _internet_answer(question: str) -> dict[str, object] | None:
    result = _search_medical_result(question)
    if not result:
        return None

    page_html = _http_get(result["url"])
    summary = _extract_page_summary(page_html)
    if not summary:
        return None

    source_host = (urlparse(result["url"]).hostname or result["url"]).replace("www.", "")
    return {
        "answer": (
            f"{summary} This answer was pulled from an online medical source and is still general information, "
            f"not a diagnosis or treatment plan."
        ),
        "topic": "internet medical answer",
        "source_title": result["title"] or source_host,
        "source_url": result["url"],
        "source_host": source_host,
    }


def get_medical_answer(question: str) -> dict[str, object]:
    text = normalize_text(question)
    if not text:
        return {
            "answer": "Ask a specific health or nutrition question — for example vitamins, diet patterns, sleep, or how to use reports in this app.",
            "topic": "help",
        }

    if _looks_medical_question(text):
        try:
            online = _internet_answer(question)
            if online:
                return online
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError):
            pass

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if api_key:
        try:
            body = _openai_answer(question, api_key)
            return {"answer": body, "topic": "openai"}
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
            # Fall back to offline knowledge base if the API is unavailable.
            pass

    return _local_answer(text)
