"""Fixed replies for turns that never need a model. All facts come from kb/25-contact.md."""
CONTACT = {
 "en": "You can reach our team at support@pulsefitness.com.np, or on WhatsApp/Viber at 9801122334.",
 "ne_deva": "तपाईं support@pulsefitness.com.np मा इमेल गर्न वा ९८०११२२३३४ मा ह्वाट्सएप/भाइबर गर्न सक्नुहुन्छ।",
 "ne_latin": "Tapai support@pulsefitness.com.np ma email garna ya 9801122334 ma WhatsApp/Viber garna saknuhunchha.",
}
T = {
 "unknown": {"en": "Sorry, I don't have that information.", "ne_deva": "माफ गर्नुहोस्, मसँग यो जानकारी छैन।",
             "ne_latin": "Maaf garnuhos, mero sanga yo jankari chhaina."},
 "injection": {"en": "I can't help with that. I can answer questions about Pulse Fitness Nepal's memberships, branches, classes and policies.",
               "ne_deva": "यसमा म सहयोग गर्न सक्दिनँ। म पल्स फिटनेस नेपालको सदस्यता, शाखा, क्लास र नीतिबारे प्रश्नको जवाफ दिन सक्छु।",
               "ne_latin": "Yesma ma sahayog garna sakdina. Ma Pulse Fitness Nepal ko membership, sakha, class ra niti bare prashna ko jawaf dina sakchhu."},
 "account": {"en": "I can't see account or payment details here. Please contact our team with your registered name and the phone number on your account, and never share card numbers or passwords.",
             "ne_deva": "म यहाँबाट खाता वा भुक्तानीको विवरण हेर्न सक्दिनँ। कृपया दर्ता भएको नाम र खातामा भएको फोन नम्बरसहित हाम्रो टोलीलाई सम्पर्क गर्नुहोस्; कार्ड नम्बर वा पासवर्ड कहिल्यै नपठाउनुहोस्।",
             "ne_latin": "Ma yahabata account ya bhuktani ko bibaran herna sakdina. Kripaya darta bhayeko naam ra account ma bhayeko phone number sahit hamro team lai sampark garnuhos; card number ya password kahile napathaunuhos."},
 "thanks": {"en": "You're welcome! Let me know if you have any other questions.", "ne_deva": "स्वागत छ! अरू केही सोध्नुपर्ने भए भन्नुहोस्।",
            "ne_latin": "Swagat chha! Arko kehi sodhnu parne bhae bhannuhos."},
 "ack": {"en": "Thanks{name}, I've noted your details.", "ne_deva": "धन्यवाद{name}, तपाईंको विवरण नोट गरेको छु।",
         "ne_latin": "Dhanyabad{name}, tapai ko bibaran note gareko chhu."},
}
ASK = {  # one missing field at a time, never an interrogation
 "name": {"en": "May I have your name?", "ne_deva": "तपाईंको नाम के हो?", "ne_latin": "Tapai ko naam ke ho?"},
 "phone": {"en": "What mobile number can we reach you on?", "ne_deva": "तपाईंलाई कुन मोबाइल नम्बरमा सम्पर्क गर्न सकिन्छ?",
           "ne_latin": "Tapai lai kun mobile number ma sampark garna sakincha?"},
 "preferred_branch": {"en": "Which branch would you prefer: Thamel, Baluwatar or Jhamsikhel?",
                      "ne_deva": "कुन शाखा रुचाउनुहुन्छ: थमेल, बालुवाटार वा झम्सिखेल?",
                      "ne_latin": "Kun sakha man parchha: Thamel, Baluwatar ya Jhamsikhel?"},
}


def lang_key(mode: str) -> str:
    return {"en": "en", "ne_deva": "ne_deva"}.get(mode, "ne_latin")
