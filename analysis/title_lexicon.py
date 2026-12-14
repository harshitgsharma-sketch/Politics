"""Shared title lexicon for ideas 1, 2 and 8: actor and topic dictionaries for Hindi/English news titles."""
import re

GOV_ACTORS = r"\bmodi\b|मोदी|\bbjp\b|भाजपा|बीजेपी|amit shah|अमित शाह|\byogi\b|योगी|\bnda\b|एनडीए|nadda|नड्डा|fadnavis|फडणवीस|himanta|हिमंत|suvendu|शुभेंदु|samrat choudhary|सम्राट चौधरी|rekha gupta|रेखा गुप्ता|mohan yadav|मोहन यादव|nitish|नीतीश|rajnath|राजनाथ|jaishankar|जयशंकर|sitharaman|सीतारमण|dhami|धामी|bhajan ?lal|सरकार|govt|government|मंत्री|minister|\brss\b|आरएसएस|संघ|bhagwat|भागवत"
OPP_ACTORS = r"rahul|राहुल|congress|कांग्रेस|akhilesh|अखिलेश|samajwadi|सपा\b|\bsp\b|mamata|ममता|\btmc\b|टीएमसी|tejashwi|तेजस्वी|\brjd\b|राजद|lalu|लालू|kejriwal|केजरीवाल|\baap\b|owaisi|ओवैसी|stalin|स्टालिन|\bdmk\b|kharge|खड़गे|खरगे|priyanka|प्रियंका|india alliance|इंडिया गठबंधन|india bloc|विपक्ष|opposition|uddhav|उद्धव|sharad pawar|शरद पवार|hemant soren|हेमंत सोरेन|revanth|रेवंत|siddaramaiah|सिद्धारमैया|shivakumar|शिवकुमार|mayawati|मायावती|\bbsp\b|बसपा"
TOPICS = {
    "accountability": r"vote chori|वोट चोरी|\bsir\b|एसआईआर|voter list|वोटर लिस्ट|election commission|चुनाव आयोग|gyanesh|ज्ञानेश|\bcec\b|evm|ईवीएम|paper leak|पेपर लीक|neet|नीट|बेरोजगार|unemploy|महंगाई|inflation|घोटाल|scam|corrupt|भ्रष्टाचार|\bed\b|\bcbi\b|ईडी|सीबीआई|manipur|मणिपुर|adani|अडानी|cockroach|कॉकरोच|\bcjp\b|protest|प्रदर्शन|आंदोलन|farmer|किसान",
    "security_nation": r"pakistan|पाकिस्तान|sindoor|सिंदूर|pahalgam|पहलगाम|army|सेना|\bwar\b|जंग|युद्ध|terror|आतंक|china|चीन|munir|मुनीर|bangladesh|बांग्लादेश|घुसपैठ|infiltrat|surgical|border|सीमा",
    "religion_identity": r"hindu|हिंदू|हिन्दू|muslim|मुस्लिम|मुसलमान|waqf|वक्फ|mandir|मंदिर|masjid|मस्जिद|ram |राम |sanatan|सनातन|namaz|नमाज|deepam|दीपम|ucc|caa|nrc|जाति|caste|आरक्षण|reservation",
    "elections": r"election|चुनाव|exit poll|एग्जिट पोल|opinion poll|ओपिनियन पोल|survey|सर्वे|seat|सीट|result|नतीजे|रिजल्ट|वोटिंग|voting|poll\b|उपचुनाव|by-?poll|gathbandhan|गठबंधन|ticket|टिकट|delimitation|परिसीमन",
}
POLITICAL = "|".join([GOV_ACTORS, OPP_ACTORS] + list(TOPICS.values()) + [r"parliament|संसद|lok sabha|लोकसभा|rajya sabha|राज्यसभा|supreme court|सुप्रीम कोर्ट|cm |मुख्यमंत्री|पीएम|\bpm\b|netanagri|interview|इंटरव्यू|politic|राजनीति|सियासत|नेता"])
_c = {k: re.compile(v, re.I) for k, v in TOPICS.items()}
GOV_RE, OPP_RE, POL_RE = (re.compile(x, re.I) for x in (GOV_ACTORS, OPP_ACTORS, POLITICAL))


def tag(title):
    t = str(title)
    out = {"political": bool(POL_RE.search(t)), "gov_actor": bool(GOV_RE.search(t)), "opp_actor": bool(OPP_RE.search(t))}
    for k, r in _c.items():
        out["topic_" + k] = bool(r.search(t))
    return out
