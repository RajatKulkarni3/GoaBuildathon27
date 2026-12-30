// Needs native-speaker review before public release.
// Primary path only (Check, Result, Help, warnings, share text). Offline fixed strings — no LLM translation.
export const hi = {
  langLabel: "हिंदी",
  needsReviewNote: "हिंदी अनुवाद — मूल भाषी समीक्षा लंबित (Draft Hindi translation — needs native-speaker review).",
  appName: "Vigil",
  appSubtitle: "ऐप सुरक्षा जांच",
  nav: {
    check: "जांचें",
    history: "इतिहास",
    help: "मदद",
    connect: "कनेक्शन",
    analytics: "विश्लेषण",
    model: "मॉडल",
  },
  expertToggle: "विशेषज्ञ दृश्य",
  status: {
    connected: "कंप्यूटर से जुड़ा है",
    disconnected: "अभी कंप्यूटर से कनेक्शन नहीं हो रहा है।",
    retry: "फिर से कोशिश करें",
  },
  check: {
    title: "इंस्टॉल करने से पहले ऐप जांचें",
    lead: "क्या व्हाट्सएप, एसएमएस या ईमेल पर कोई ऐप फ़ाइल मिली? यहां जांचने से वह आपके फोन में कभी चलती या इंस्टॉल नहीं होती।",
    chooseButton: "ऐप फ़ाइल चुनें (.apk)",
    dropHint: "या फ़ाइल को यहां खींचकर छोड़ें",
    claimHeading: "मैसेज में इसे क्या बताया गया था? (वैकल्पिक)",
    scanningTitle: "फ़ाइल की जांच हो रही है...",
    scanningNote: "आपके फोन पर कुछ भी इंस्टॉल या खोला नहीं जा रहा है।",
    samplesTitle: "उदाहरण रिपोर्ट देखें",
    samplesLead: "नमूना परिणाम, लाइव विश्लेषण नहीं — ये पहले से बने काल्पनिक डेटा पर आधारित हैं।",
    sampleBadge: "नमूना परिणाम, लाइव विश्लेषण नहीं",
    limitedCheck: "सीमित जांच: मॉडल लोड नहीं है।",
    splitNotSupported: "समर्थित नहीं है, जांच नहीं की गई: .apks, .xapk और .aab बंडल अभी समर्थित नहीं हैं। कृपया एक सामान्य .apk फ़ाइल चुनें।",
  },
  result: {
    backToCheck: "दूसरा ऐप जांचें",
    sampleNotice: "नमूना परिणाम, लाइव विश्लेषण नहीं — यह केवल प्रदर्शन के लिए काल्पनिक डेटा से बना है।",
    reasonsHeading: "हम ऐसा क्यों कह रहे हैं",
    contradictionsHeading: "वादा बनाम हकीकत में अंतर",
    nextStepsHeading: "अभी क्या करें",
    alreadyInstalled: "मैंने इसे पहले ही इंस्टॉल कर लिया",
    shareTrusted: "किसी भरोसेमंद व्यक्ति को भेजें",
    downloadCard: "चेतावनी कार्ड PNG डाउनलोड करें",
    copiedShare: "सारांश कॉपी हो गया — इसे व्हाट्सएप या एसएमएस में पेस्ट करें।",
    showDetails: "विवरण देखें",
    hideDetails: "विवरण छिपाएं",
    officialReminder:
      "व्हाट्सएप, एसएमएस या ईमेल में भेजे गए ऐप कभी इंस्टॉल न करें। बैंकिंग, सरकारी और ज़रूरी ऐप केवल आधिकारिक ऐप स्टोर से ही इंस्टॉल करें।",
    bands: {
      "High risk": "अधिक जोखिम",
      "Needs review": "समीक्षा आवश्यक",
      "No major indicators found": "कोई बड़े संकेत नहीं मिले",
    },
    headlines: {
      "High risk": "इस ऐप को इंस्टॉल न करें",
      "Needs review": "इंस्टॉल करने से पहले रुकें — किसी जानकार से पूछें",
      "No major indicators found": "कोई बड़े चेतावनी संकेत नहीं मिले — फिर भी सावधान रहें",
    },
    summaries: {
      "High risk":
        "इस ऐप में ऐसी क्षमताएं हैं जिनका ठगी (स्कैम) में अक्सर दुरुपयोग होता है। केवल इसी से यह साबित नहीं होता कि यह मैलवेयर है — लेकिन अगर यह किसी मैसेज या अनजान लिंक से आया है, तो इसे इंस्टॉल न करें।",
    },
  },
  help: {
    title: "मदद और सीखें",
    emergencyTitle: "पहले ही इंस्टॉल कर लिया — अब क्या करें?",
    countryLabel: "हेल्पलाइन देश",
    helplineIndiaNote: "भारत राष्ट्रीय साइबर अपराध हेल्पलाइन: 1930 · पोर्टल: cybercrime.gov.in",
  },
} as const;
