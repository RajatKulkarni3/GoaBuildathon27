// Needs native-speaker review before public release.
// Primary path only (Check, Result, Help, warnings, share text). Offline fixed strings — no LLM translation.
export const mr = {
  langLabel: "मराठी",
  needsReviewNote: "मराठी भाषांतर — मूळ भाषिकांच्या पुनरावलोकनाची गरज आहे (Draft Marathi translation — needs native-speaker review).",
  appName: "Vigil",
  appSubtitle: "ॲप धोका तपासणी",
  nav: {
    check: "तपासा",
    history: "इतिहास",
    help: "मदत",
    connect: "कनेक्शन",
    analytics: "विश्लेषण",
    model: "मॉडेल",
  },
  expertToggle: "तज्ज्ञ दृश्य",
  status: {
    connected: "संगणकाशी जोडलेले आहे",
    disconnected: "सध्या संगणकाशी संपर्क होत नाही आहे.",
    retry: "पुन्हा प्रयत्न करा",
  },
  check: {
    title: "इंस्टॉल करण्यापूर्वी ॲप तपासा",
    lead: "व्हॉट्सॲप, एसएमएस किंवा ईमेलवर ॲप फाईल मिळाली का? येथे तपासल्याने ती तुमच्या फोनवर कधीही सुरू किंवा इंस्टॉल होत नाही.",
    chooseButton: "ॲप फाईल निवडा (.apk)",
    dropHint: "किंवा फाईल येथे ड्रॅग करून सोडा",
    claimHeading: "मेसेजमध्ये हे ॲप काय आहे असे सांगितले होते? (पर्यायी)",
    scanningTitle: "फाईलीची तपासणी सुरू आहे...",
    scanningNote: "तुमच्या फोनवर काहीही इंस्टॉल किंवा उघडले जात नाही.",
    samplesTitle: "नमुना अहवाल पहा",
    samplesLead: "नमुना निकाल, थेट विश्लेषण नाही — हे आधी तयार केलेल्या काल्पनिक माहितीवर आधारित आहेत.",
    sampleBadge: "नमुना निकाल, थेट विश्लेषण नाही",
    limitedCheck: "मर्यादित तपासणी: मॉडेल लोड झालेले नाही.",
    splitNotSupported: "समर्थित नाही, तपासणी केली नाही: .apks, .xapk आणि .aab बंडल सध्या समर्थित नाहीत. कृपया सामान्य .apk फाईल निवडा.",
  },
  result: {
    backToCheck: "दुसरे ॲप तपासा",
    sampleNotice: "नमुना निकाल, थेट विश्लेषण नाही — हा केवळ प्रात्यक्षिकासाठी काल्पनिक माहितीवर आधारित आहे.",
    reasonsHeading: "आम्ही असे का म्हणत आहोत",
    contradictionsHeading: "दावा विरुद्ध प्रत्यक्ष क्षमता",
    nextStepsHeading: "आता लगेच काय करावे",
    alreadyInstalled: "मी हे ॲप आधीच इंस्टॉल केले आहे",
    shareTrusted: "विश्वासू व्यक्तीला पाठवा",
    downloadCard: "चेतावणी कार्ड PNG डाउनलोड करा",
    copiedShare: "सारांश कॉपी झाला — व्हॉट्सॲप किंवा एसएमएसमध्ये पेस्ट करा.",
    showDetails: "तपशील पहा",
    hideDetails: "तपशील लपवा",
    officialReminder:
      "व्हॉट्सॲप, एसएमएस किंवा ईमेलद्वारे आलेली ॲप्स कधीही इंस्टॉल करू नका. बँकिंग, सरकारी व महत्त्वाची ॲप्स नेहमी अधिकृत ॲप स्टोअरवरूनच घ्या.",
    bands: {
      "High risk": "जास्त धोका",
      "Needs review": "तपासणी आवश्यक",
      "No major indicators found": "कोणतेही मोठे संकेत आढळले नाहीत",
    },
    headlines: {
      "High risk": "हे ॲप इंस्टॉल करू नका",
      "Needs review": "इंस्टॉल करण्यापूर्वी थांबा — जाणकारांचा सल्ला घ्या",
      "No major indicators found": "कोणतेही मोठे धोक्याचे संकेत आढळले नाहीत — तरीही काळजी घ्या",
    },
    summaries: {
      "High risk":
        "या ॲपमध्ये अशा क्षमता आहेत ज्यांचा फसवणुकीसाठी (स्कॅम) वारंवार गैरवापर होतो. केवळ यावरून ते मालवेअर आहे हे सिद्ध होत नाही — परंतु ते एखाद्या मेसेज किंवा अनोळखी लिंकमधून आले असेल, तर ते इंस्टॉल करू नका.",
    },
  },
  help: {
    title: "मदत आणि माहिती",
    emergencyTitle: "आधीच इंस्टॉल केले आहे — आता काय करावे?",
    countryLabel: "हेल्पलाइन देश",
    helplineIndiaNote: "भारत राष्ट्रीय सायबर गुन्हे हेल्पलाइन: 1930 · पोर्टल: cybercrime.gov.in",
  },
} as const;
